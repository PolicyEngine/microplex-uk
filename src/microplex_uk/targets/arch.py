"""Arch consumer-fact target providers for UK calibration targets."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from microplex.core import EntityType
from microplex.targets import (
    TargetAggregation,
    TargetFilter,
    TargetProvider,
    TargetQuery,
    TargetSet,
    TargetSpec,
    apply_target_query,
    load_arch_consumer_facts,
)


@dataclass(frozen=True)
class UKArchConceptMapping:
    """Mapping from an Arch canonical concept to a PolicyEngine UK target."""

    name: str
    variable: str
    aggregation: TargetAggregation = TargetAggregation.SUM
    entity: EntityType = EntityType.HOUSEHOLD


UK_ARCH_CONCEPT_TO_TARGET: Mapping[str, UKArchConceptMapping] = {
    "uk_public_sector.income_tax_receipts_accrued": UKArchConceptMapping(
        "obr/income_tax",
        "income_tax",
    ),
    "uk_public_sector.national_insurance_contributions_accrued": UKArchConceptMapping(
        "obr/ni",
        "ni_employee",
    ),
    "uk_public_sector.class_1_employee_nics_accrued": UKArchConceptMapping(
        "obr/ni_employee",
        "ni_employee",
    ),
    "uk_public_sector.class_1_employer_nics_accrued": UKArchConceptMapping(
        "obr/ni_employer",
        "ni_employer",
    ),
    "uk_public_sector.class_2_and_class_4_self_employed_nics_accrued": UKArchConceptMapping(
        "obr/ni_self_employed",
        "ni_self_employed",
    ),
    "uk_public_sector.value_added_tax_receipts_cash": UKArchConceptMapping(
        "obr/vat",
        "vat",
    ),
    "uk_public_sector.fuel_duty_receipts_cash": UKArchConceptMapping(
        "obr/fuel_duties",
        "fuel_duty",
    ),
    "uk_public_sector.capital_gains_tax_receipts_cash": UKArchConceptMapping(
        "obr/capital_gains_tax",
        "capital_gains_tax",
    ),
    "uk_public_sector.stamp_duty_land_tax_receipts_cash": UKArchConceptMapping(
        "obr/sdlt",
        "stamp_duty_land_tax",
    ),
    "uk_public_sector.council_tax_receipts_net_cash": UKArchConceptMapping(
        "obr/council_tax",
        "council_tax",
    ),
    "uk_public_sector.council_tax_receipts_cash": UKArchConceptMapping(
        "obr/council_tax",
        "council_tax",
    ),
    "uk_public_sector.domestic_rates_receipts_cash": UKArchConceptMapping(
        "obr/domestic_rates",
        "domestic_rates",
    ),
    "uk_public_sector.housing_benefit_expenditure_not_on_jsa": UKArchConceptMapping(
        "obr/housing_benefit",
        "housing_benefit",
    ),
    "uk_public_sector.dla_and_pip_expenditure": UKArchConceptMapping(
        "obr/pip",
        "pip",
    ),
    "uk_public_sector.incapacity_benefits_expenditure": UKArchConceptMapping(
        "obr/esa",
        "esa_income",
    ),
    "uk_public_sector.attendance_allowance_expenditure": UKArchConceptMapping(
        "obr/attendance_allowance",
        "attendance_allowance",
    ),
    "uk_public_sector.pension_credit_expenditure": UKArchConceptMapping(
        "obr/pension_credit",
        "pension_credit",
    ),
    "uk_public_sector.carers_allowance_expenditure": UKArchConceptMapping(
        "obr/carers_allowance",
        "carers_allowance",
    ),
    "uk_public_sector.statutory_maternity_pay_expenditure": UKArchConceptMapping(
        "obr/statutory_maternity_pay",
        "statutory_maternity_pay",
    ),
    "uk_public_sector.winter_fuel_payment_expenditure": UKArchConceptMapping(
        "obr/winter_fuel_allowance",
        "winter_fuel_allowance",
    ),
    "uk_public_sector.universal_credit_expenditure_welfare_cap": UKArchConceptMapping(
        "obr/universal_credit_in_cap",
        "universal_credit",
    ),
    "uk_public_sector.child_benefit_expenditure": UKArchConceptMapping(
        "obr/child_benefit",
        "child_benefit",
    ),
    "uk_public_sector.state_pension_expenditure": UKArchConceptMapping(
        "obr/state_pension",
        "state_pension",
    ),
    "uk_public_sector.jobseekers_allowance_expenditure": UKArchConceptMapping(
        "obr/jobseekers_allowance",
        "jsa",
    ),
    "uk_public_sector.universal_credit_expenditure_outside_welfare_cap": UKArchConceptMapping(
        "obr/universal_credit_outside_cap",
        "universal_credit",
    ),
    "uk_public_sector.bbc_licence_fee_receipts_cash": UKArchConceptMapping(
        "obr/tv_licence_fee",
        "tv_licence",
    ),
    "uk_pensions.pension_salary_sacrifice_employee_count": UKArchConceptMapping(
        "hmrc/salary_sacrifice_users",
        "pension_contributions_via_salary_sacrifice",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "isc.independent_school_pupil_count": UKArchConceptMapping(
        "obr/private_school_students",
        "attends_private_school",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_pension_tax_relief.income_tax_relief_from_salary_sacrifice": UKArchConceptMapping(
        "hmrc/salary_sacrifice_it_relief",
        "income_tax",
    ),
    "uk_pension_tax_relief.nics_relief_from_salary_sacrifice": UKArchConceptMapping(
        "hmrc/salary_sacrifice_nics_relief",
        "ni_employee",
    ),
}


class ArchConsumerFactJSONLUKTargetProvider(TargetProvider):
    """Read UK Arch consumer-contract JSONL facts as microplex targets."""

    def __init__(
        self,
        paths: str | Path | Iterable[str | Path],
        *,
        concept_mappings: Mapping[str, UKArchConceptMapping] | None = None,
    ) -> None:
        if isinstance(paths, (str, Path)):
            self.paths = (Path(paths),)
        else:
            self.paths = tuple(Path(path) for path in paths)
        self.concept_mappings = concept_mappings or UK_ARCH_CONCEPT_TO_TARGET

    def load_target_set(self, query: TargetQuery | None = None) -> TargetSet:
        query = query or TargetQuery()
        provider_filters = dict(query.provider_filters)
        period = query.period if isinstance(query.period, int) else None
        variables = _as_string_tuple(provider_filters.get("variables"))
        sources = _as_string_tuple(provider_filters.get("sources"))
        geographic_levels = _as_string_tuple(provider_filters.get("geographic_levels"))
        concepts = _as_string_tuple(provider_filters.get("concepts"))

        specs: list[TargetSpec] = []
        for fact in load_arch_consumer_facts(self.paths):
            target = self._fact_to_target_spec(fact.row)
            if target is None:
                continue
            if period is not None and target.period != period:
                continue
            if variables and target.metadata["variable"] not in variables:
                continue
            if sources and (target.source or "") not in sources:
                continue
            if geographic_levels and target.metadata["geographic_level"] not in geographic_levels:
                continue
            if concepts and target.metadata["concept"] not in concepts:
                continue
            specs.append(target)

        return apply_target_query(
            TargetSet(specs),
            TargetQuery(
                period=query.period,
                entity=query.entity,
                names=query.names,
                metadata_filters=query.metadata_filters,
            ),
        )

    def _fact_to_target_spec(self, row: Mapping[str, Any]) -> TargetSpec | None:
        concept = _arch_consumer_fact_concept(row)
        if concept is None:
            return None
        mapping = self.concept_mappings.get(concept)
        if mapping is None:
            return None

        geography = _mapping_value(row.get("geography"))
        source = _mapping_value(row.get("source"))
        observed_measure = _mapping_value(row.get("observed_measure"))
        concept_alignment = _mapping_value(row.get("concept_alignment"))
        lineage = _mapping_value(row.get("lineage"))
        target_variable = _target_variable_for_arch_fact(mapping, row)

        geography_level = _microplex_geographic_level(geography)
        geography_id = geography.get("id")
        filters = (
            *_geography_filters(geography_level, geography_id),
            *_constraint_filters(row, target_variable),
        )
        source_name = str(
            source.get("source_name")
            or observed_measure.get("source_name")
            or "arch"
        )
        period = _arch_consumer_fact_period(row)

        return TargetSpec(
            name=_target_name_for_arch_fact(mapping.name, geography_id, row),
            entity=mapping.entity,
            value=_numeric_value(row.get("value")),
            period=period,
            measure=(
                None
                if mapping.aggregation is TargetAggregation.COUNT
                else target_variable
            ),
            aggregation=mapping.aggregation,
            filters=filters,
            source=source_name,
            units=observed_measure.get("unit"),
            metadata={
                "variable": target_variable,
                "geographic_level": geography_level,
                "geo_code": geography_id,
                "geo_name": geography.get("name"),
                "concept": concept,
                "source_concept": concept_alignment.get("source_concept")
                or observed_measure.get("source_concept"),
                "source_table": source.get("source_table")
                or observed_measure.get("source_table"),
                "source_url": source.get("url"),
                "source_record_id": lineage.get("source_record_id"),
                "source_cell_keys": tuple(lineage.get("source_cell_keys") or ()),
                "source_row_keys": tuple(lineage.get("source_row_keys") or ()),
                "forecast_vintage": source.get("vintage"),
                "period_type": _mapping_value(row.get("period")).get("type"),
                "schema_version": row.get("schema_version"),
            },
        )


def _as_string_tuple(value: object) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(str(item) for item in value)


def _arch_consumer_fact_concept(row: Mapping[str, Any]) -> str | None:
    concept_alignment = _mapping_value(row.get("concept_alignment"))
    observed_measure = _mapping_value(row.get("observed_measure"))
    concept = concept_alignment.get("canonical_concept") or observed_measure.get(
        "source_concept"
    )
    return str(concept) if concept is not None else None


def _arch_consumer_fact_period(row: Mapping[str, Any]) -> int:
    period = _mapping_value(row.get("period"))
    value = period["value"]
    if period.get("type") == "month" and isinstance(value, str):
        return int(value.split("-", maxsplit=1)[0])
    if period.get("type") == "tax_year" and isinstance(value, str):
        return _tax_year_string_to_period(value)
    return int(value)


def _tax_year_string_to_period(value: str) -> int:
    if " to " in value:
        return int(value.rsplit(" to ", maxsplit=1)[1])
    start, separator, end = value.partition("-")
    if not separator:
        return int(value)
    if len(end) == 2:
        return int(start[:2] + end)
    return int(end)


def _microplex_geographic_level(geography: Mapping[str, Any]) -> str:
    level = str(geography.get("level") or "").lower()
    geography_id = geography.get("id")
    if level == "country" and geography_id == "GBR":
        return "national"
    return level


def _geography_filters(
    geography_level: str,
    geography_id: object,
) -> tuple[TargetFilter, ...]:
    if not geography_id or geography_level == "national":
        return ()
    if geography_level not in {"country", "region", "constituency", "local_authority"}:
        return ()
    return (TargetFilter(feature=geography_level, operator="==", value=geography_id),)


def _constraint_filters(
    row: Mapping[str, Any],
    target_variable: str,
) -> tuple[TargetFilter, ...]:
    universe_constraints = _mapping_value(row.get("universe_constraints"))
    filters: list[TargetFilter] = []
    amount_filters: list[TargetFilter] = []
    for constraint in universe_constraints.get("constraints") or ():
        if not isinstance(constraint, Mapping):
            continue
        variable = constraint.get("variable")
        operator = constraint.get("operator")
        value = constraint.get("value")
        if (
            variable == "salary_sacrifice.uses_pension_salary_sacrifice"
            and operator == "=="
            and value is True
        ):
            filters.append(
                TargetFilter(feature=target_variable, operator=">", value=0)
            )
        elif variable == "salary_sacrifice.annual_pension_contribution":
            amount_filters.append(
                TargetFilter(
                    feature=target_variable,
                    operator=str(operator),
                    value=value,
                )
            )
        elif (
            variable == "school.sector"
            and operator == "=="
            and value == "independent"
            and target_variable == "attends_private_school"
        ):
            filters.append(TargetFilter(feature=target_variable, operator="==", value=True))
    return (*filters, *amount_filters)


def _target_variable_for_arch_fact(
    mapping: UKArchConceptMapping,
    row: Mapping[str, Any],
) -> str:
    if mapping.name != "hmrc/salary_sacrifice_nics_relief":
        return mapping.variable
    layout = _mapping_value(row.get("layout"))
    source_row_id = str(layout.get("source_row_id"))
    if source_row_id == "class_1_secondary_employer":
        return "ni_employer"
    return "ni_employee"


def _target_name_for_arch_fact(
    base_name: str,
    geography_id: object,
    row: Mapping[str, Any],
) -> str:
    if base_name != "obr/council_tax":
        if base_name == "hmrc/salary_sacrifice_users":
            layout = _mapping_value(row.get("layout"))
            suffixes = {
                "all_users": "total",
                "above_2000": "above_cap",
                "at_or_below_2000": "below_cap",
            }
            suffix = suffixes.get(str(layout.get("source_row_id")))
            return f"{base_name}_{suffix}" if suffix else base_name
        if base_name == "hmrc/salary_sacrifice_it_relief":
            layout = _mapping_value(row.get("layout"))
            suffixes = {
                "total": "total",
                "basic_rate": "basic_rate",
                "higher_rate": "higher_rate",
                "additional_rate": "additional_rate",
            }
            suffix = suffixes.get(str(layout.get("source_row_id")))
            return f"{base_name}_{suffix}" if suffix else base_name
        if base_name == "hmrc/salary_sacrifice_nics_relief":
            layout = _mapping_value(row.get("layout"))
            source_row_id = str(layout.get("source_row_id"))
            if source_row_id == "class_1_secondary_employer":
                return "hmrc/salary_sacrifice_employer_nics_relief"
            if source_row_id == "class_1_primary_employee":
                return "hmrc/salary_sacrifice_employee_nics_relief"
        return base_name
    country_suffixes = {
        "ENG": "england",
        "SCT": "scotland",
        "WLS": "wales",
    }
    suffix = country_suffixes.get(str(geography_id))
    return f"{base_name}_{suffix}" if suffix else base_name


def _numeric_value(value: object) -> float:
    if isinstance(value, bool) or value is None:
        raise ValueError(f"Arch consumer fact value is not numeric: {value!r}")
    if isinstance(value, (int, float, str)):
        return float(value)
    raise ValueError(f"Arch consumer fact value is not numeric: {value!r}")


def _mapping_value(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


__all__ = [
    "ArchConsumerFactJSONLUKTargetProvider",
    "UK_ARCH_CONCEPT_TO_TARGET",
    "UKArchConceptMapping",
]
