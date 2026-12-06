import csv
import os
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from pathlib import Path

# GTK-backed Qt themes can abort with stale GNOME schemas; Windows should use
# its native Qt platform theme.
if sys.platform.startswith("linux"):
    os.environ["QT_QPA_PLATFORMTHEME"] = "generic"

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QApplication,
    QDateEdit,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QFormLayout,
    QGroupBox,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    QSpinBox,
)

from finance import (
    Bill,
    Statement,
    calculate_statement,
    commercial_current_value,
    compare_discount_methods,
    replacement_maturity_days,
    replacement_nominal,
    weighted_average_days,
)


INPUT_HEADERS = (
    "N° de\neffet",
    "Banque\ndomiciliataire",
    "Valeur nominale\n(DT)",
    "Date d'échéance\n(JJ/MM/AAAA)",
    "Jours de\nbanque",
    "Commission fixe\n(DT)",
)
RESULT_HEADERS = (
    "Effet",
    "Banque\ndomiciliataire",
    "Valeur nominale\n(DT)",
    "Échéance",
    "Jours\nd'agios",
    "Escompte\n(DT)",
    "Commission d'endos\n(DT)",
    "Commission fixe\n(DT)",
    "TVA (DT)",
    "Agios (DT)",
    "Net reçu\n(DT)",
)
EQUIVALENCE_HEADERS = ("Effet", "Valeur nominale (DT)", "Échéance")


def parse_decimal(value: str, field: str) -> Decimal:
    try:
        result = Decimal(value.strip().replace(",", "."))
    except InvalidOperation as error:
        raise ValueError(f"{field} : saisissez un nombre valide.") from error
    if not result.is_finite():
        raise ValueError(f"{field} : saisissez un nombre valide.")
    return result


def format_money(value: Decimal) -> str:
    return f"{value:,.3f}".replace(",", " ").replace(".", ",")


class DiscountWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Finance | Escompte commercial")
        self.resize(1120, 700)
        self.setMinimumSize(760, 520)
        self.statement: Statement | None = None

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(22, 18, 22, 22)
        layout.setSpacing(14)

        title = QLabel("Finance · Escompte commercial")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Bordereau bancaire, comparaison des méthodes et effets de remplacement"
        )
        subtitle.setObjectName("pageSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        self.tabs = QTabWidget()
        self.tabs.addTab(
            self.scrollable_page(self.build_discount_page()), "Escompte simple"
        )
        self.tabs.addTab(
            self.scrollable_page(self.build_statement_page()), "Bordereau d'escompte"
        )
        self.tabs.addTab(
            self.scrollable_page(self.build_equivalence_page()),
            "Échéances et équivalence",
        )
        layout.addWidget(self.tabs)
        self.setCentralWidget(root)
        self.setStyleSheet(
            """
            QMainWindow, QWidget { background: #f4f6fa; color: #172b4d; }
            QLabel#pageTitle { font-size: 23px; font-weight: 700; color: #12355b; }
            QLabel#pageSubtitle { color: #5e6c84; font-size: 13px; }
            QTabWidget::pane { background: #ffffff; border: 1px solid #d9e1ec; border-radius: 8px; }
            QTabBar::tab { background: #e8edf5; color: #344563; padding: 10px 18px; margin-right: 4px; border-top-left-radius: 6px; border-top-right-radius: 6px; }
            QTabBar::tab:selected { background: #ffffff; color: #145da0; font-weight: 700; }
            QGroupBox { background: #ffffff; border: 1px solid #d9e1ec; border-radius: 8px; margin-top: 12px; padding: 12px; font-weight: 700; }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; color: #344563; }
            QTableWidget { background: #ffffff; alternate-background-color: #f3f6fb; border: 1px solid #d9e1ec; gridline-color: #e8edf5; selection-background-color: #dcecff; selection-color: #12355b; }
            QHeaderView::section { background: #eaf0f7; color: #344563; border: 0; border-right: 1px solid #d9e1ec; border-bottom: 1px solid #d9e1ec; padding: 5px; font-weight: 700; }
            QPushButton { background: #ffffff; border: 1px solid #b8c5d6; border-radius: 5px; padding: 8px 13px; color: #253858; }
            QPushButton:hover { background: #edf4fc; border-color: #6b9bd1; }
            QPushButton#primaryButton { background: #1769aa; color: #ffffff; border-color: #1769aa; font-weight: 700; }
            QPushButton#primaryButton:hover { background: #125589; }
            QDateEdit, QDoubleSpinBox, QSpinBox { background: #ffffff; border: 1px solid #b8c5d6; border-radius: 4px; padding: 5px 7px; min-width: 120px; }
            QLabel#summary { background: #edf4fc; border: 1px solid #c8dbee; border-radius: 6px; padding: 10px; font-weight: 600; }
            """
        )
        self.add_bill_row()
        self.add_equivalence_row()

    @staticmethod
    def scrollable_page(content: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)
        return scroll

    def build_discount_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        settings = QFormLayout()
        self.comparison_nominal = QDoubleSpinBox()
        self.comparison_nominal.setRange(0.001, 1_000_000_000)
        self.comparison_nominal.setDecimals(3)
        self.comparison_nominal.setValue(10750)
        self.comparison_nominal.setSuffix(" DT")
        self.comparison_rate = self.rate_input(14.0)
        self.comparison_days = QSpinBox()
        self.comparison_days.setRange(0, 100000)
        self.comparison_days.setValue(180)
        self.comparison_days.setSuffix(" jours")
        settings.addRow("Valeur nominale à l'échéance", self.comparison_nominal)
        settings.addRow("Taux annuel d'escompte (%)", self.comparison_rate)
        settings.addRow("Durée résiduelle", self.comparison_days)
        settings_group = QGroupBox("Données de l'effet")
        settings_group.setLayout(settings)
        layout.addWidget(settings_group)

        formula = QLabel(
            "Compare l'escompte commercial (base : valeur nominale) à l'escompte "
            "rationnel (base : valeur actuelle) et estime le taux de revient "
            "commercial sur 365 jours."
        )
        formula.setWordWrap(True)
        layout.addWidget(formula)

        calculate_button = QPushButton("Comparer les méthodes")
        calculate_button.setObjectName("primaryButton")
        calculate_button.clicked.connect(self.calculate_discount_comparison)
        layout.addWidget(calculate_button, alignment=Qt.AlignmentFlag.AlignLeft)

        self.comparison_result = QLabel(
            "Saisissez les caractéristiques de l'effet pour afficher les deux méthodes."
        )
        self.comparison_result.setObjectName("summary")
        self.comparison_result.setWordWrap(True)
        self.comparison_result.setMinimumHeight(125)
        layout.addWidget(self.comparison_result)
        layout.addStretch()
        return page

    def calculate_discount_comparison(self) -> None:
        try:
            result = compare_discount_methods(
                Decimal(str(self.comparison_nominal.value())),
                Decimal(str(self.comparison_rate.value())),
                self.comparison_days.value(),
            )
        except ValueError as error:
            QMessageBox.warning(self, "Données invalides", str(error))
            return

        cost_rate = (
            f"{self.format_days(result.cost_rate_percent)} %"
            if result.cost_rate_percent is not None
            else "Non défini pour cette durée ou ce montant net"
        )
        self.comparison_result.setText(
            f"ESCOMPTE COMMERCIAL\n"
            f"Escompte : {format_money(result.commercial_discount)} DT  |  "
            f"Net reçu : {format_money(result.commercial_net)} DT\n\n"
            f"ESCOMPTE RATIONNEL\n"
            f"Valeur actuelle : {format_money(result.rational_value)} DT  |  "
            f"Escompte : {format_money(result.rational_discount)} DT\n\n"
            f"Taux de revient commercial (base 365) : {cost_rate}"
        )

    def build_statement_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        settings = QFormLayout()

        self.discount_date = QDateEdit(QDate.currentDate())
        self.discount_date.setCalendarPopup(True)
        self.discount_date.setDisplayFormat("dd/MM/yyyy")
        self.discount_rate = self.rate_input(9.5)
        self.endorsement_rate = self.rate_input(0.5)
        self.vat_rate = self.rate_input(18.0)
        settings.addRow("Date de remise", self.discount_date)
        settings.addRow("Taux d'escompte (%)", self.discount_rate)
        settings.addRow("Taux de commission d'endos (%)", self.endorsement_rate)
        settings.addRow("TVA sur commissions (%)", self.vat_rate)
        settings_group = QGroupBox("Paramètres de la remise")
        settings_group.setLayout(settings)
        layout.addWidget(settings_group)

        self.input_table = QTableWidget(0, len(INPUT_HEADERS))
        self.input_table.setHorizontalHeaderLabels(INPUT_HEADERS)
        self.configure_table(
            self.input_table, (75, 150, 145, 180, 110, 150), editable=True
        )
        self.input_table.setMinimumHeight(120)
        input_group = QGroupBox("Effets à escompter")
        input_layout = QVBoxLayout(input_group)
        input_layout.addWidget(self.input_table)

        controls = QHBoxLayout()
        add_button = QPushButton("Ajouter un effet")
        remove_button = QPushButton("Supprimer la sélection")
        calculate_button = QPushButton("Calculer le bordereau")
        calculate_button.setObjectName("primaryButton")
        export_button = QPushButton("Exporter en CSV")
        add_button.clicked.connect(self.add_bill_row)
        remove_button.clicked.connect(self.remove_selected_rows)
        calculate_button.clicked.connect(self.calculate)
        export_button.clicked.connect(self.export_csv)
        controls.addWidget(add_button)
        controls.addWidget(remove_button)
        controls.addStretch()
        controls.addWidget(calculate_button)
        controls.addWidget(export_button)
        input_layout.addLayout(controls)
        layout.addWidget(input_group)

        self.result_table = QTableWidget(0, len(RESULT_HEADERS))
        self.result_table.setHorizontalHeaderLabels(RESULT_HEADERS)
        self.configure_table(
            self.result_table,
            (75, 150, 145, 110, 90, 110, 160, 140, 90, 100, 105),
            editable=False,
        )
        self.result_table.setMinimumHeight(145)
        result_group = QGroupBox("Résultats détaillés")
        result_layout = QVBoxLayout(result_group)
        result_layout.addWidget(self.result_table)
        layout.addWidget(result_group, stretch=1)

        self.summary = QLabel("Renseignez les effets puis calculez le bordereau.")
        self.summary.setObjectName("summary")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        return page

    def build_equivalence_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        settings = QFormLayout()
        self.reference_date = QDateEdit(QDate.currentDate())
        self.reference_date.setCalendarPopup(True)
        self.reference_date.setDisplayFormat("dd/MM/yyyy")
        self.equivalence_rate = self.rate_input(10.6)
        self.target_maturity = QDateEdit(QDate.currentDate().addDays(60))
        self.target_maturity.setCalendarPopup(True)
        self.target_maturity.setDisplayFormat("dd/MM/yyyy")
        self.replacement_amount = QDoubleSpinBox()
        self.replacement_amount.setRange(0, 1_000_000_000)
        self.replacement_amount.setDecimals(3)
        self.replacement_amount.setValue(0)
        self.replacement_amount.setSuffix(" DT")
        settings.addRow("Date d'équivalence", self.reference_date)
        settings.addRow("Taux d'escompte (%)", self.equivalence_rate)
        settings.addRow("Échéance cible", self.target_maturity)
        settings.addRow("Nominal imposé (0 = calculer)", self.replacement_amount)
        settings_group = QGroupBox("Paramètres de l'équivalence")
        settings_group.setLayout(settings)
        layout.addWidget(settings_group)

        self.equivalence_table = QTableWidget(0, len(EQUIVALENCE_HEADERS))
        self.equivalence_table.setHorizontalHeaderLabels(EQUIVALENCE_HEADERS)
        self.configure_table(
            self.equivalence_table, (190, 220, 200), editable=True
        )
        self.equivalence_table.setMinimumHeight(145)
        effects_group = QGroupBox("Effets à remplacer")
        effects_layout = QVBoxLayout(effects_group)
        effects_layout.addWidget(self.equivalence_table)
        controls = QHBoxLayout()
        add_button = QPushButton("Ajouter un effet")
        remove_button = QPushButton("Supprimer la sélection")
        calculate_button = QPushButton("Calculer l'équivalence")
        calculate_button.setObjectName("primaryButton")
        add_button.clicked.connect(self.add_equivalence_row)
        remove_button.clicked.connect(self.remove_equivalence_rows)
        calculate_button.clicked.connect(self.calculate_equivalence)
        controls.addWidget(add_button)
        controls.addWidget(remove_button)
        controls.addStretch()
        controls.addWidget(calculate_button)
        effects_layout.addLayout(controls)
        layout.addWidget(effects_group, stretch=1)

        self.equivalence_result = QLabel(
            "Saisissez les effets, puis calculez leur échéance moyenne ou un remplacement."
        )
        self.equivalence_result.setObjectName("summary")
        self.equivalence_result.setWordWrap(True)
        layout.addWidget(self.equivalence_result)
        return page

    @staticmethod
    def configure_table(
        table: QTableWidget, column_widths: tuple[int, ...], editable: bool
    ) -> None:
        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setMinimumHeight(48)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        table.setWordWrap(True)
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(34)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        table.setEditTriggers(
            QTableWidget.EditTrigger.AllEditTriggers
            if editable
            else QTableWidget.EditTrigger.NoEditTriggers
        )
        for column, width in enumerate(column_widths):
            table.setColumnWidth(column, width)
            item = table.horizontalHeaderItem(column)
            if item is not None:
                item.setToolTip(item.text().replace("\n", " "))

    @staticmethod
    def rate_input(default: float) -> QDoubleSpinBox:
        widget = QDoubleSpinBox()
        widget.setRange(0, 100)
        widget.setDecimals(3)
        widget.setValue(default)
        widget.setSuffix(" %")
        return widget

    def add_bill_row(self) -> None:
        row = self.input_table.rowCount()
        self.input_table.insertRow(row)
        today = date.today()
        self.set_cell(row, 0, str(row + 1))
        self.set_cell(row, 1, "")
        self.set_cell(row, 2, "1000,000")
        self.set_date_cell(
            self.input_table, row, 3, today + timedelta(days=30)
        )
        self.set_cell(row, 4, "0")
        self.set_cell(row, 5, "0,000")

    def add_equivalence_row(self) -> None:
        row = self.equivalence_table.rowCount()
        self.equivalence_table.insertRow(row)
        maturity = date.today() + timedelta(days=30)
        self.equivalence_table.setItem(
            row, 0, QTableWidgetItem(f"Effet {row + 1}")
        )
        nominal_item = QTableWidgetItem("1000,000")
        nominal_item.setTextAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self.equivalence_table.setItem(row, 1, nominal_item)
        self.set_date_cell(self.equivalence_table, row, 2, maturity)

    @staticmethod
    def set_date_cell(
        table: QTableWidget, row: int, column: int, value: date
    ) -> None:
        editor = QDateEdit(QDate(value.year, value.month, value.day))
        editor.setCalendarPopup(True)
        editor.setDisplayFormat("dd/MM/yyyy")
        editor.setToolTip("Choisir la date dans le calendrier")
        table.setCellWidget(row, column, editor)

    def set_cell(self, row: int, column: int, text: str) -> None:
        item = QTableWidgetItem(text)
        if column in (2, 4, 5):
            item.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
        self.input_table.setItem(row, column, item)

    def remove_selected_rows(self) -> None:
        rows = sorted({index.row() for index in self.input_table.selectedIndexes()}, reverse=True)
        for row in rows:
            self.input_table.removeRow(row)

    def remove_equivalence_rows(self) -> None:
        rows = sorted(
            {index.row() for index in self.equivalence_table.selectedIndexes()},
            reverse=True,
        )
        for row in rows:
            self.equivalence_table.removeRow(row)

    @staticmethod
    def as_date(qdate: QDate) -> date:
        return date(qdate.year(), qdate.month(), qdate.day())

    def read_equivalence_bills(self) -> list[Bill]:
        bills: list[Bill] = []
        for row in range(self.equivalence_table.rowCount()):
            def value(column: int) -> str:
                item = self.equivalence_table.item(row, column)
                return item.text().strip() if item else ""

            reference = value(0) or f"Effet {row + 1}"
            nominal = parse_decimal(value(1), f"{reference}, valeur nominale")
            date_editor = self.equivalence_table.cellWidget(row, 2)
            if isinstance(date_editor, QDateEdit):
                maturity = self.as_date(date_editor.date())
            else:
                try:
                    maturity = datetime.strptime(value(2), "%d/%m/%Y").date()
                except ValueError as error:
                    raise ValueError(
                        f"{reference} : échéance attendue au format JJ/MM/AAAA."
                    ) from error
            bills.append(
                Bill(reference=reference, bank="", nominal=nominal, maturity=maturity)
            )
        return bills

    def calculate_equivalence(self) -> None:
        try:
            reference_date = self.as_date(self.reference_date.date())
            target_date = self.as_date(self.target_maturity.date())
            rate = Decimal(str(self.equivalence_rate.value()))
            bills = self.read_equivalence_bills()
            average_days = weighted_average_days(bills, reference_date)
            current_value = commercial_current_value(bills, reference_date, rate)
            rounded_average_days = int(
                average_days.to_integral_value(rounding=ROUND_CEILING)
            )
            average_date = reference_date + timedelta(days=rounded_average_days)

            replacement_amount = Decimal(
                str(self.replacement_amount.value())
            )
            if replacement_amount > 0:
                replacement_days = replacement_maturity_days(
                    bills, reference_date, rate, replacement_amount
                )
                rounded_replacement_days = int(
                    replacement_days.to_integral_value(rounding=ROUND_CEILING)
                )
                replacement_date = reference_date + timedelta(
                    days=rounded_replacement_days
                )
                replacement_summary = (
                    f"Échéance du remplacement de "
                    f"{format_money(replacement_amount)} DT : "
                    f"{replacement_date.strftime('%d/%m/%Y')} "
                    f"({self.format_days(replacement_days)} jours, par excès)."
                )
            else:
                amount = replacement_nominal(
                    bills, reference_date, rate, target_date
                )
                replacement_summary = (
                    f"Nominal équivalent à l'échéance du "
                    f"{target_date.strftime('%d/%m/%Y')} : "
                    f"{format_money(amount)} DT."
                )
        except ValueError as error:
            QMessageBox.warning(self, "Données invalides", str(error))
            return

        self.equivalence_result.setText(
            f"Valeur actuelle commerciale : {format_money(current_value)} DT  |  "
            f"Échéance moyenne : {self.format_days(average_days)} jours "
            f"(date arrondie par excès : {average_date.strftime('%d/%m/%Y')}).\n"
            f"{replacement_summary}"
        )

    @staticmethod
    def format_days(value: Decimal) -> str:
        return f"{value:.3f}".replace(".", ",")

    def read_bills(self) -> list[Bill]:
        bills: list[Bill] = []
        for row in range(self.input_table.rowCount()):
            def value(column: int) -> str:
                item = self.input_table.item(row, column)
                return item.text().strip() if item else ""

            reference = value(0) or str(row + 1)
            bank = value(1)
            nominal = parse_decimal(value(2), f"Effet {reference}, valeur nominale")
            date_editor = self.input_table.cellWidget(row, 3)
            if isinstance(date_editor, QDateEdit):
                maturity = self.as_date(date_editor.date())
            else:
                try:
                    maturity = datetime.strptime(value(3), "%d/%m/%Y").date()
                except ValueError as error:
                    raise ValueError(
                        f"Effet {reference} : échéance attendue au format JJ/MM/AAAA."
                    ) from error
            try:
                bank_days = int(value(4))
            except ValueError as error:
                raise ValueError(
                    f"Effet {reference} : jours de banque invalides."
                ) from error
            fixed_commission = parse_decimal(
                value(5), f"Effet {reference}, commission fixe"
            )
            bills.append(
                Bill(
                    reference=reference,
                    bank=bank,
                    nominal=nominal,
                    maturity=maturity,
                    bank_days=bank_days,
                    fixed_commission=fixed_commission,
                )
            )
        return bills

    def calculate(self) -> None:
        try:
            statement = calculate_statement(
                self.read_bills(),
                self.as_date(self.discount_date.date()),
                Decimal(str(self.discount_rate.value())),
                Decimal(str(self.endorsement_rate.value())),
                Decimal(str(self.vat_rate.value())),
            )
        except ValueError as error:
            QMessageBox.warning(self, "Données invalides", str(error))
            return

        self.statement = statement
        self.result_table.setRowCount(len(statement.lines))
        for row, line in enumerate(statement.lines):
            values = (
                line.bill.reference,
                line.bill.bank,
                format_money(line.bill.nominal),
                line.bill.maturity.strftime("%d/%m/%Y"),
                str(line.agio_days),
                format_money(line.discount),
                format_money(line.endorsement_commission),
                format_money(line.fixed_commission),
                format_money(line.vat),
                format_money(line.total_agios),
                format_money(line.net_value),
            )
            for column, text in enumerate(values):
                item = QTableWidgetItem(text)
                if column >= 2:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                self.result_table.setItem(row, column, item)

        self.summary.setText(
            f"Total nominal : {format_money(statement.total_nominal)} DT   |   "
            f"Escomptes : {format_money(statement.total_discount)} DT   |   "
            f"Commissions d'endos : "
            f"{format_money(statement.total_endorsement_commission)} DT   |   "
            f"Commissions fixes : {format_money(statement.total_fixed_commission)} DT   |   "
            f"TVA : {format_money(statement.total_vat)} DT   |   "
            f"Agios : {format_money(statement.total_agios)} DT   |   "
            f"Net à recevoir : {format_money(statement.net_proceeds)} DT"
        )

    def export_csv(self) -> None:
        if self.statement is None:
            QMessageBox.information(
                self, "Bordereau", "Calculez d'abord le bordereau."
            )
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "Exporter le bordereau", "bordereau_escompte.csv", "CSV (*.csv)"
        )
        if not filename:
            return

        try:
            with Path(filename).open("w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file, delimiter=";")
                writer.writerow(header.replace("\n", " ") for header in RESULT_HEADERS)
                for line in self.statement.lines:
                    writer.writerow(
                        (
                            line.bill.reference,
                            line.bill.bank,
                            format_money(line.bill.nominal),
                            line.bill.maturity.strftime("%d/%m/%Y"),
                            line.agio_days,
                            format_money(line.discount),
                            format_money(line.endorsement_commission),
                            format_money(line.fixed_commission),
                            format_money(line.vat),
                            format_money(line.total_agios),
                            format_money(line.net_value),
                        )
                    )
                writer.writerow(())
                writer.writerow(("Total nominal", format_money(self.statement.total_nominal)))
                writer.writerow(("Total escompte", format_money(self.statement.total_discount)))
                writer.writerow(
                    (
                        "Total commissions d'endos",
                        format_money(self.statement.total_endorsement_commission),
                    )
                )
                writer.writerow(
                    ("Total commissions fixes", format_money(self.statement.total_fixed_commission))
                )
                writer.writerow(("Total TVA", format_money(self.statement.total_vat)))
                writer.writerow(("Agios", format_money(self.statement.total_agios)))
                writer.writerow(("Net à recevoir", format_money(self.statement.net_proceeds)))
        except OSError as error:
            QMessageBox.critical(self, "Erreur d'export", str(error))
            return
        QMessageBox.information(self, "Bordereau", "Export CSV terminé.")


def main() -> int:
    app = QApplication(sys.argv)
    window = DiscountWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
