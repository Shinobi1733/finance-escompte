from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP


ZERO = Decimal("0")
MONEY_QUANTUM = Decimal("0.001")


def money(value: Decimal) -> Decimal:
    return value.quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Bill:
    reference: str
    bank: str
    nominal: Decimal
    maturity: date
    bank_days: int = 0
    fixed_commission: Decimal = ZERO


@dataclass(frozen=True)
class DiscountLine:
    bill: Bill
    agio_days: int
    discount: Decimal
    endorsement_commission: Decimal
    fixed_commission: Decimal
    vat: Decimal
    total_agios: Decimal
    net_value: Decimal


@dataclass(frozen=True)
class Statement:
    lines: tuple[DiscountLine, ...]
    total_nominal: Decimal
    total_discount: Decimal
    total_endorsement_commission: Decimal
    total_fixed_commission: Decimal
    total_vat: Decimal
    total_agios: Decimal
    net_proceeds: Decimal


@dataclass(frozen=True)
class DiscountComparison:
    commercial_discount: Decimal
    commercial_net: Decimal
    rational_value: Decimal
    rational_discount: Decimal
    cost_rate_percent: Decimal | None


def _validate_rate(rate_percent: Decimal, label: str) -> None:
    if not ZERO <= rate_percent <= Decimal("100"):
        raise ValueError(f"{label} doit être compris entre 0 et 100 %.")


def compare_discount_methods(
    nominal: Decimal, annual_rate_percent: Decimal, days: int
) -> DiscountComparison:
    if nominal <= ZERO:
        raise ValueError("La valeur nominale doit être positive.")
    if days < 0:
        raise ValueError("Le nombre de jours ne peut pas être négatif.")
    _validate_rate(annual_rate_percent, "Le taux d'escompte")

    commercial_discount = money(
        nominal * annual_rate_percent * days / Decimal("36000")
    )
    commercial_net = money(nominal - commercial_discount)
    rational_value = money(
        nominal
        * Decimal("36000")
        / (Decimal("36000") + annual_rate_percent * days)
    )
    rational_discount = money(nominal - rational_value)
    cost_rate = None
    if days > 0 and commercial_net > ZERO:
        cost_rate = money(
            commercial_discount
            * Decimal("36500")
            / (commercial_net * days)
        )

    return DiscountComparison(
        commercial_discount=commercial_discount,
        commercial_net=commercial_net,
        rational_value=rational_value,
        rational_discount=rational_discount,
        cost_rate_percent=cost_rate,
    )


def weighted_average_days(bills: list[Bill], reference_date: date) -> Decimal:
    if not bills:
        raise ValueError("Ajoutez au moins un effet.")
    total_nominal = ZERO
    weighted_days = ZERO
    for bill in bills:
        if bill.nominal <= ZERO:
            raise ValueError(f"{bill.reference} : la valeur nominale doit être positive.")
        if bill.maturity < reference_date:
            raise ValueError(
                f"{bill.reference} : l'échéance ne peut pas précéder la date de référence."
            )
        days = (bill.maturity - reference_date).days
        total_nominal += bill.nominal
        weighted_days += bill.nominal * days
    return weighted_days / total_nominal


def commercial_current_value(
    bills: list[Bill], reference_date: date, annual_rate_percent: Decimal
) -> Decimal:
    if not bills:
        raise ValueError("Ajoutez au moins un effet.")
    _validate_rate(annual_rate_percent, "Le taux d'escompte")
    current_value = ZERO
    for bill in bills:
        if bill.nominal <= ZERO:
            raise ValueError(f"{bill.reference} : la valeur nominale doit être positive.")
        if bill.maturity < reference_date:
            raise ValueError(
                f"{bill.reference} : l'échéance ne peut pas précéder la date de référence."
            )
        days = (bill.maturity - reference_date).days
        discount = bill.nominal * annual_rate_percent * days / Decimal("36000")
        current_value += bill.nominal - discount
    return money(current_value)


def replacement_nominal(
    bills: list[Bill],
    reference_date: date,
    annual_rate_percent: Decimal,
    replacement_maturity: date,
) -> Decimal:
    if replacement_maturity < reference_date:
        raise ValueError("L'échéance de remplacement précède la date de référence.")
    current_value = commercial_current_value(
        bills, reference_date, annual_rate_percent
    )
    days = (replacement_maturity - reference_date).days
    remaining_value_factor = (
        Decimal("1") - annual_rate_percent * days / Decimal("36000")
    )
    if remaining_value_factor <= ZERO:
        raise ValueError(
            "Le taux et la durée rendent la valeur actuelle de l'effet nulle ou négative."
        )
    return money(current_value / remaining_value_factor)


def replacement_maturity_days(
    bills: list[Bill],
    reference_date: date,
    annual_rate_percent: Decimal,
    replacement_amount: Decimal,
) -> Decimal:
    if replacement_amount <= ZERO:
        raise ValueError("La valeur nominale de remplacement doit être positive.")
    _validate_rate(annual_rate_percent, "Le taux d'escompte")
    current_value = commercial_current_value(
        bills, reference_date, annual_rate_percent
    )
    if annual_rate_percent == ZERO:
        if replacement_amount == current_value:
            raise ValueError(
                "Avec un taux nul, toute échéance convient : la durée est indéterminée."
            )
        raise ValueError(
            "Avec un taux nul, le nominal de remplacement doit égaler la valeur actuelle."
        )
    days = (
        (replacement_amount - current_value)
        * Decimal("36000")
        / (replacement_amount * annual_rate_percent)
    )
    if days < ZERO:
        raise ValueError(
            "Le nominal de remplacement est inférieur à la valeur actuelle des effets."
        )
    return days


def calculate_statement(
    bills: list[Bill],
    discount_date: date,
    discount_rate_percent: Decimal,
    endorsement_rate_percent: Decimal,
    vat_rate_percent: Decimal,
) -> Statement:
    if not bills:
        raise ValueError("Ajoutez au moins un effet.")
    _validate_rate(discount_rate_percent, "Le taux d'escompte")
    _validate_rate(endorsement_rate_percent, "Le taux de commission d'endos")
    _validate_rate(vat_rate_percent, "Le taux de TVA")

    lines: list[DiscountLine] = []
    for bill in bills:
        if bill.nominal <= ZERO:
            raise ValueError(f"{bill.reference} : la valeur nominale doit être positive.")
        if bill.maturity < discount_date:
            raise ValueError(
                f"{bill.reference} : l'échéance ne peut pas précéder la date de remise."
            )
        if bill.bank_days < 0:
            raise ValueError(
                f"{bill.reference} : les jours de banque ne peuvent pas être négatifs."
            )
        if bill.fixed_commission < ZERO:
            raise ValueError(
                f"{bill.reference} : la commission fixe ne peut pas être négative."
            )

        # La soustraction des dates compte les jours entre la remise et l'échéance.
        agio_days = (bill.maturity - discount_date).days + bill.bank_days
        discount = money(
            bill.nominal * discount_rate_percent * agio_days / Decimal("36000")
        )
        endorsement = money(
            bill.nominal * endorsement_rate_percent * agio_days / Decimal("36000")
        )
        fixed_commission = money(bill.fixed_commission)
        vat = money(fixed_commission * vat_rate_percent / Decimal("100"))
        total_agios = money(discount + endorsement + fixed_commission + vat)
        net_value = money(bill.nominal - total_agios)

        lines.append(
            DiscountLine(
                bill=bill,
                agio_days=agio_days,
                discount=discount,
                endorsement_commission=endorsement,
                fixed_commission=fixed_commission,
                vat=vat,
                total_agios=total_agios,
                net_value=net_value,
            )
        )

    total_nominal = money(sum((line.bill.nominal for line in lines), ZERO))
    total_discount = money(sum((line.discount for line in lines), ZERO))
    total_endorsement = money(
        sum((line.endorsement_commission for line in lines), ZERO)
    )
    total_fixed = money(sum((line.fixed_commission for line in lines), ZERO))
    total_vat = money(sum((line.vat for line in lines), ZERO))
    total_agios = money(sum((line.total_agios for line in lines), ZERO))
    return Statement(
        lines=tuple(lines),
        total_nominal=total_nominal,
        total_discount=total_discount,
        total_endorsement_commission=total_endorsement,
        total_fixed_commission=total_fixed,
        total_vat=total_vat,
        total_agios=total_agios,
        net_proceeds=money(total_nominal - total_agios),
    )
