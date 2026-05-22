"""Arch consumer-fact target providers for UK calibration targets."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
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


@dataclass(frozen=True)
class _DWPBenefitClaimantProfile:
    """PolicyEngine target profile for one DWP claimant-count source row."""

    name: str
    variable: str
    entity: EntityType


@dataclass(frozen=True)
class _DWPTwoChildLimitProfile:
    """PolicyEngine target profile for one DWP two-child-limit source row."""

    name: str
    variable: str
    entity: EntityType


@dataclass(frozen=True)
class _ONSRegionalLandProfile:
    """PolicyEngine target profile row for splitting household land by region."""

    region: str
    avg_house_price: float
    dwellings: float
    avg_house_price_row: Mapping[str, Any]
    dwellings_row: Mapping[str, Any]

    @property
    def property_wealth(self) -> float:
        return self.avg_house_price * self.dwellings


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
    "uk_personal_income.savings_interest_income": UKArchConceptMapping(
        "ons/savings_interest_income",
        "savings_interest_income",
        entity=EntityType.PERSON,
    ),
    "uk_public_sector.scottish_child_payment_expenditure": UKArchConceptMapping(
        "sss/scottish_child_payment",
        "scottish_child_payment",
        entity=EntityType.PERSON,
    ),
    "uk_housing.council_tax_chargeable_dwellings": UKArchConceptMapping(
        "voa/council_tax",
        "council_tax_band",
        aggregation=TargetAggregation.COUNT,
    ),
    "uk_housing.average_band_d_council_tax": UKArchConceptMapping(
        "ons/council_tax_band_d",
        "council_tax_band_d_amount",
        aggregation=TargetAggregation.MEAN,
    ),
    "uk_public_sector.council_tax_income": UKArchConceptMapping(
        "housing/council_tax_net",
        "council_tax_less_benefit",
    ),
    "uk_housing.dwelling_count": UKArchConceptMapping(
        "ons/tenure",
        "tenure_type",
        aggregation=TargetAggregation.COUNT,
    ),
    "uk_households.household_count": UKArchConceptMapping(
        "ons/household_type",
        "family_type",
        aggregation=TargetAggregation.COUNT,
    ),
    "uk_demographics.population": UKArchConceptMapping(
        "ons/demographics",
        "age",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_demographics.population_count": UKArchConceptMapping(
        "ons/demographics",
        "age",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_demographics.live_birth_count": UKArchConceptMapping(
        "ons/demographics",
        "age",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_personal_independence_payment.daily_living_component_claimants": UKArchConceptMapping(
        "dwp/pip_dl_claimants",
        "pip_dl_category",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_social_security.benefit_claimants": UKArchConceptMapping(
        "dwp/benefit_claimants",
        "benefit_claimants",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.HOUSEHOLD,
    ),
    "uk_benefit_cap.capped_universal_credit_households": UKArchConceptMapping(
        "dwp/benefit_capped_households",
        "benefit_cap_reduction",
        aggregation=TargetAggregation.COUNT,
    ),
    "uk_universal_credit.households": UKArchConceptMapping(
        "dwp/uc_payment_dist",
        "universal_credit",
        aggregation=TargetAggregation.COUNT,
    ),
    "uk_universal_credit.two_child_limit_households": UKArchConceptMapping(
        "dwp/uc/two_child_limit",
        "uc_is_child_limit_affected",
        aggregation=TargetAggregation.COUNT,
    ),
    "uk_universal_credit.two_child_limit_children_within_households": UKArchConceptMapping(
        "dwp/uc/two_child_limit",
        "is_child",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_universal_credit.two_child_limit_affected_children": UKArchConceptMapping(
        "dwp/uc/two_child_limit",
        "uc_is_child_limit_affected",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "household_transport.car_or_van_availability_household_share": UKArchConceptMapping(
        "nts/household_vehicle_availability",
        "num_vehicles",
        aggregation=TargetAggregation.COUNT,
    ),
    "uk_housing.mean_weekly_social_rent": UKArchConceptMapping(
        "housing/rent_social",
        "rent",
    ),
    "uk_housing.average_monthly_private_rent": UKArchConceptMapping(
        "housing/rent_private",
        "rent",
    ),
    "uk_personal_income.self_employment_income_recipients": UKArchConceptMapping(
        "hmrc/spi_income_band",
        "self_employment_income",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_personal_income.self_employment_income": UKArchConceptMapping(
        "hmrc/spi_income_band",
        "self_employment_income",
        entity=EntityType.PERSON,
    ),
    "uk_personal_income.employment_income_recipients": UKArchConceptMapping(
        "hmrc/spi_income_band",
        "employment_income",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_personal_income.employment_income": UKArchConceptMapping(
        "hmrc/spi_income_band",
        "employment_income",
        entity=EntityType.PERSON,
    ),
    "uk_personal_income.state_pension_recipients": UKArchConceptMapping(
        "hmrc/spi_income_band",
        "state_pension",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_personal_income.state_pension": UKArchConceptMapping(
        "hmrc/spi_income_band",
        "state_pension",
        entity=EntityType.PERSON,
    ),
    "uk_personal_income.private_pension_income_recipients": UKArchConceptMapping(
        "hmrc/spi_income_band",
        "private_pension_income",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_personal_income.private_pension_income": UKArchConceptMapping(
        "hmrc/spi_income_band",
        "private_pension_income",
        entity=EntityType.PERSON,
    ),
    "uk_personal_income.property_income_recipients": UKArchConceptMapping(
        "hmrc/spi_income_band",
        "property_income",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_personal_income.property_income": UKArchConceptMapping(
        "hmrc/spi_income_band",
        "property_income",
        entity=EntityType.PERSON,
    ),
    "uk_personal_income.dividend_income_recipients": UKArchConceptMapping(
        "hmrc/spi_income_band",
        "dividend_income",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_personal_income.dividend_income": UKArchConceptMapping(
        "hmrc/spi_income_band",
        "dividend_income",
        entity=EntityType.PERSON,
    ),
    "uk_wealth.land_value": UKArchConceptMapping(
        "ons/land_value",
        "land_value",
    ),
    "uk_student_loans.borrowers_liable_to_repay": UKArchConceptMapping(
        "slc/borrowers_liable",
        "student_loan_plan",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_student_loans.borrowers_above_repayment_threshold": UKArchConceptMapping(
        "slc/borrowers_above_threshold",
        "student_loan_plan",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_student_support.maintenance_loan_recipients": UKArchConceptMapping(
        "slc/maintenance_loan_recipients",
        "maintenance_loan",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_student_support.maintenance_loan_amount_paid": UKArchConceptMapping(
        "slc/maintenance_loan_spend",
        "maintenance_loan",
        entity=EntityType.PERSON,
    ),
    "uk_student_support.targeted_support_recipients": UKArchConceptMapping(
        "slc/targeted_support_recipients",
        "targeted_support",
        aggregation=TargetAggregation.COUNT,
        entity=EntityType.PERSON,
    ),
    "uk_student_support.targeted_support_amount_awarded": UKArchConceptMapping(
        "slc/targeted_support_spend",
        "targeted_support",
        entity=EntityType.PERSON,
    ),
    "uk_student_loans.net_repayments_posted": UKArchConceptMapping(
        "slc/student_loan_repayment",
        "student_loan_repayment",
        entity=EntityType.PERSON,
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

        rows = [fact.row for fact in load_arch_consumer_facts(self.paths)]

        specs: list[TargetSpec] = []
        for row in rows:
            target = self._fact_to_target_spec(row)
            if target is None:
                continue
            specs.append(target)
        specs.extend(self._slc_repayment_rollup_targets(rows))
        specs.extend(self._benefit_cap_total_reduction_rollup_targets(rows))
        specs.extend(self._council_tax_net_rollup_targets(rows))
        specs.extend(self._salary_sacrifice_relief_projection_targets(rows))
        specs.extend(self._ons_savings_interest_projection_targets(rows))
        specs.extend(self._obr_private_school_projection_targets(rows))
        specs.extend(self._obr_salary_sacrifice_static_targets(rows))
        specs.extend(self._ons_land_value_targets(rows))

        selected_specs: list[TargetSpec] = []
        for target in specs:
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
            selected_specs.append(target)

        return apply_target_query(
            TargetSet(selected_specs),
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
        if not _is_supported_arch_fact(mapping, row):
            return None
        if _is_slc_repayment_rollup_component(row):
            return None
        if _is_benefit_cap_total_reduction_rollup_component(row):
            return None

        geography = _mapping_value(row.get("geography"))
        source = _mapping_value(row.get("source"))
        observed_measure = _mapping_value(row.get("observed_measure"))
        concept_alignment = _mapping_value(row.get("concept_alignment"))
        lineage = _mapping_value(row.get("lineage"))
        target_variable = _target_variable_for_arch_fact(mapping, row)

        source_geography_level = _microplex_geographic_level(geography)
        source_geography_id = geography.get("id")
        geography_level, geography_id = _target_geography_for_arch_fact(
            mapping,
            source_geography_level,
            source_geography_id,
        )
        microplex_geo_code = _microplex_geography_code(geography_level, geography_id)
        filters = (
            *_geography_filters(geography_level, geography_id),
            *_constraint_filters(row, target_variable),
        )
        source_name = str(
            source.get("source_name")
            or observed_measure.get("source_name")
            or "arch"
        )
        source_name = _target_source_for_arch_fact(mapping, source_name)
        period = _target_period_for_arch_fact(mapping.name, row)
        target_value = _target_value_for_arch_fact(mapping, row, target_variable)
        value_metadata = _target_value_metadata(mapping, row, target_variable)
        entity = _target_entity_for_arch_fact(mapping, row, target_variable)

        return TargetSpec(
            name=_target_name_for_arch_fact(
                mapping.name,
                source_geography_id,
                row,
                target_variable,
            ),
            entity=entity,
            value=target_value,
            period=period,
            measure=(
                None
                if mapping.aggregation is TargetAggregation.COUNT
                else target_variable
            ),
            aggregation=mapping.aggregation,
            filters=filters,
            source=source_name,
            units=_target_units_for_arch_fact(mapping, observed_measure.get("unit")),
            metadata={
                "variable": target_variable,
                "geographic_level": geography_level,
                "geo_code": microplex_geo_code,
                "geo_name": _target_geography_name_for_arch_fact(
                    mapping,
                    geography,
                    geography_id,
                ),
                "source_geographic_level": source_geography_level,
                "source_geo_code": source_geography_id,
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
                **value_metadata,
            },
        )

    def _slc_repayment_rollup_targets(
        self,
        rows: Iterable[Mapping[str, Any]],
    ) -> list[TargetSpec]:
        if "uk_student_loans.net_repayments_posted" not in self.concept_mappings:
            return []
        component_rows = [
            row for row in rows if _is_slc_repayment_rollup_component(row)
        ]
        if not component_rows:
            return []

        groups = {
            "plan_2": ("plan_2_full_time", "plan_2_part_time"),
            "postgraduate": ("postgraduate_masters", "postgraduate_doctoral"),
            "plan_5": ("plan_5_full_time", "plan_5_part_time"),
        }
        grouped_rows: dict[tuple[object, object, object], list[Mapping[str, Any]]] = {}
        for row in component_rows:
            period = _mapping_value(row.get("period"))
            geography = _mapping_value(row.get("geography"))
            key = (period.get("type"), period.get("value"), geography.get("id"))
            grouped_rows.setdefault(key, []).append(row)

        targets: list[TargetSpec] = []
        for group in grouped_rows.values():
            by_measure = {
                str(_mapping_value(row.get("layout")).get("measure_id")): row
                for row in group
            }
            for plan, measure_ids in groups.items():
                if any(measure_id not in by_measure for measure_id in measure_ids):
                    continue
                components = [by_measure[measure_id] for measure_id in measure_ids]
                first = components[0]
                geography = _mapping_value(first.get("geography"))
                source = _mapping_value(first.get("source"))
                observed_measure = _mapping_value(first.get("observed_measure"))
                concept_alignment = _mapping_value(first.get("concept_alignment"))
                geography_level = _microplex_geographic_level(geography)
                geography_id = geography.get("id")
                country_slug = _UK_COUNTRY_TO_TARGET_SLUG.get(str(geography_id))
                if country_slug is None:
                    continue
                microplex_geo_code = _microplex_geography_code(
                    geography_level,
                    geography_id,
                )
                source_name = str(
                    source.get("source_name")
                    or observed_measure.get("source_name")
                    or "arch"
                )
                lineage_records = tuple(
                    _mapping_value(component.get("lineage")).get("source_record_id")
                    for component in components
                )
                source_cell_keys = tuple(
                    cell_key
                    for component in components
                    for cell_key in (
                        _mapping_value(component.get("lineage")).get("source_cell_keys")
                        or ()
                    )
                )
                source_row_keys = tuple(
                    row_key
                    for component in components
                    for row_key in (
                        _mapping_value(component.get("lineage")).get("source_row_keys")
                        or ()
                    )
                )
                target_name = f"slc/student_loan_repayment/{country_slug}/{plan}"
                targets.append(
                    TargetSpec(
                        name=target_name,
                        entity=EntityType.PERSON,
                        value=sum(
                            _numeric_value(component.get("value"))
                            for component in components
                        ),
                        period=_arch_consumer_fact_period(first),
                        measure="student_loan_repayment",
                        aggregation=TargetAggregation.SUM,
                        filters=(
                            *_geography_filters(geography_level, geography_id),
                            TargetFilter(
                                feature="student_loan_plan",
                                operator="==",
                                value=_student_loan_plan_value(plan),
                            ),
                        ),
                        source=source_name,
                        units=observed_measure.get("unit"),
                        metadata={
                            "variable": "student_loan_repayment",
                            "geographic_level": geography_level,
                            "geo_code": microplex_geo_code,
                            "geo_name": _microplex_geography_name_from_source(
                                geography
                            ),
                            "source_geo_code": geography_id,
                            "concept": "uk_student_loans.net_repayments_posted",
                            "source_concept": concept_alignment.get("source_concept")
                            or observed_measure.get("source_concept"),
                            "source_table": source.get("source_table")
                            or observed_measure.get("source_table"),
                            "source_url": source.get("url"),
                            "source_record_id": None,
                            "source_record_ids": lineage_records,
                            "source_cell_keys": source_cell_keys,
                            "source_row_keys": source_row_keys,
                            "component_measure_ids": measure_ids,
                            "rollup": True,
                            "forecast_vintage": source.get("vintage"),
                            "period_type": _mapping_value(first.get("period")).get(
                                "type"
                            ),
                            "schema_version": first.get("schema_version"),
                        },
                    )
                )
        return targets

    def _benefit_cap_total_reduction_rollup_targets(
        self,
        rows: Iterable[Mapping[str, Any]],
    ) -> list[TargetSpec]:
        if "uk_benefit_cap.capped_universal_credit_households" not in self.concept_mappings:
            return []
        component_rows = [
            row
            for row in rows
            if _is_benefit_cap_total_reduction_rollup_component(row)
        ]
        if not component_rows:
            return []

        grouped_rows: dict[tuple[object, object, object], list[Mapping[str, Any]]] = {}
        for row in component_rows:
            period = _mapping_value(row.get("period"))
            geography = _mapping_value(row.get("geography"))
            key = (period.get("type"), period.get("value"), geography.get("id"))
            grouped_rows.setdefault(key, []).append(row)

        targets: list[TargetSpec] = []
        for group in grouped_rows.values():
            if not group:
                continue
            first = group[0]
            geography = _mapping_value(first.get("geography"))
            source = _mapping_value(first.get("source"))
            observed_measure = _mapping_value(first.get("observed_measure"))
            concept_alignment = _mapping_value(first.get("concept_alignment"))
            geography_level = _microplex_geographic_level(geography)
            geography_id = geography.get("id")
            microplex_geo_code = _microplex_geography_code(geography_level, geography_id)
            source_name = str(
                source.get("source_name")
                or observed_measure.get("source_name")
                or "arch"
            )
            component_values = {
                str(_mapping_value(row.get("layout")).get("measure_id")): _numeric_value(
                    row.get("value")
                )
                for row in group
            }
            raw_annualized_value = sum(
                _numeric_value(row.get("value"))
                * _benefit_cap_monthly_reduction_midpoint(row)
                * 12
                for row in group
            )
            target_value = math.floor(raw_annualized_value / 1_000) * 1_000
            lineage_records = tuple(
                _mapping_value(component.get("lineage")).get("source_record_id")
                for component in group
            )
            source_cell_keys = tuple(
                cell_key
                for component in group
                for cell_key in (
                    _mapping_value(component.get("lineage")).get("source_cell_keys")
                    or ()
                )
            )
            source_row_keys = tuple(
                row_key
                for component in group
                for row_key in (
                    _mapping_value(component.get("lineage")).get("source_row_keys")
                    or ()
                )
            )
            targets.append(
                TargetSpec(
                    name="dwp/benefit_cap_total_reduction",
                    entity=EntityType.HOUSEHOLD,
                    value=target_value,
                    period=_arch_consumer_fact_period(first),
                    measure="benefit_cap_reduction",
                    aggregation=TargetAggregation.SUM,
                    filters=_geography_filters(geography_level, geography_id),
                    source=source_name,
                    units="gbp",
                    metadata={
                        "variable": "benefit_cap_reduction",
                        "geographic_level": geography_level,
                        "geo_code": microplex_geo_code,
                        "geo_name": _microplex_geography_name_from_source(geography),
                        "source_geo_code": geography_id,
                        "concept": "uk_benefit_cap.capped_universal_credit_households",
                        "source_concept": concept_alignment.get("source_concept")
                        or observed_measure.get("source_concept"),
                        "source_table": source.get("source_table")
                        or observed_measure.get("source_table"),
                        "source_url": source.get("url"),
                        "source_record_id": None,
                        "source_record_ids": lineage_records,
                        "source_cell_keys": source_cell_keys,
                        "source_row_keys": source_row_keys,
                        "component_measure_ids": tuple(component_values),
                        "component_values": component_values,
                        "rollup": True,
                        "source_midpoint_annualized_value": raw_annualized_value,
                        "target_adjustment": "monthly_band_midpoint_annualized_floor_to_1000",
                        "forecast_vintage": source.get("vintage"),
                        "period_type": _mapping_value(first.get("period")).get("type"),
                        "schema_version": first.get("schema_version"),
                    },
                )
            )
        return targets

    def _council_tax_net_rollup_targets(
        self,
        rows: Iterable[Mapping[str, Any]],
    ) -> list[TargetSpec]:
        if "uk_public_sector.council_tax_income" not in self.concept_mappings:
            return []

        taxbase_rows = [
            row for row in rows if _is_mhclg_council_taxbase_after_support_fact(row)
        ]
        band_d_rows = [
            row for row in rows if _is_mhclg_average_band_d_council_tax_fact(row)
        ]
        if not taxbase_rows or not band_d_rows:
            return []

        band_d_by_code = {
            _microplex_geography_code(
                "local_authority",
                _mapping_value(row.get("geography")).get("id"),
            ): row
            for row in band_d_rows
        }

        targets: list[TargetSpec] = []
        for taxbase_row in taxbase_rows:
            taxbase_geography = _mapping_value(taxbase_row.get("geography"))
            source_geography_id = taxbase_geography.get("id")
            microplex_geo_code = _microplex_geography_code(
                "local_authority",
                source_geography_id,
            )
            band_d_row = band_d_by_code.get(microplex_geo_code)
            if band_d_row is None:
                continue

            taxbase_source = _mapping_value(taxbase_row.get("source"))
            band_d_source = _mapping_value(band_d_row.get("source"))
            taxbase_measure = _mapping_value(taxbase_row.get("observed_measure"))
            band_d_measure = _mapping_value(band_d_row.get("observed_measure"))
            taxbase_lineage = _mapping_value(taxbase_row.get("lineage"))
            band_d_lineage = _mapping_value(band_d_row.get("lineage"))
            taxbase_period = _mapping_value(taxbase_row.get("period"))
            band_d_period = _mapping_value(band_d_row.get("period"))
            taxbase_layout = _mapping_value(taxbase_row.get("layout"))
            band_d_layout = _mapping_value(band_d_row.get("layout"))

            taxbase_value = _numeric_value(taxbase_row.get("value"))
            band_d_source_value = _numeric_value(band_d_row.get("value"))
            band_d_value = round(band_d_source_value, 2)
            source_cell_keys = tuple(
                taxbase_lineage.get("source_cell_keys") or (),
            ) + tuple(band_d_lineage.get("source_cell_keys") or ())
            source_row_keys = tuple(
                taxbase_lineage.get("source_row_keys") or (),
            ) + tuple(band_d_lineage.get("source_row_keys") or ())

            targets.append(
                TargetSpec(
                    name=_local_authority_target_name(
                        "housing/council_tax_net",
                        source_geography_id,
                    ),
                    entity=EntityType.HOUSEHOLD,
                    value=taxbase_value * band_d_value,
                    period=_target_period_for_arch_fact(
                        "ons/council_tax_band_d",
                        band_d_row,
                    ),
                    measure="council_tax_less_benefit",
                    aggregation=TargetAggregation.SUM,
                    filters=_geography_filters(
                        "local_authority",
                        source_geography_id,
                    ),
                    source="mhclg",
                    units="gbp",
                    metadata={
                        "variable": "council_tax_less_benefit",
                        "geographic_level": "local_authority",
                        "geo_code": microplex_geo_code,
                        "geo_name": _microplex_geography_name_from_source(
                            taxbase_geography,
                        ),
                        "source_geo_code": source_geography_id,
                        "concept": "uk_public_sector.council_tax_income",
                        "source_concept": (
                            "mhclg.tax_base_after_allowance_for_council_tax_support"
                            "_times_average_band_d_council_tax"
                        ),
                        "source_concepts": (
                            taxbase_measure.get("source_concept"),
                            band_d_measure.get("source_concept"),
                        ),
                        "source_table": (
                            "MHCLG council taxbase 2025 and council tax levels "
                            "2026-27"
                        ),
                        "source_tables": (
                            taxbase_source.get("source_table")
                            or taxbase_measure.get("source_table"),
                            band_d_source.get("source_table")
                            or band_d_measure.get("source_table"),
                        ),
                        "source_url": None,
                        "source_urls": (
                            taxbase_source.get("url"),
                            band_d_source.get("url"),
                        ),
                        "source_record_id": None,
                        "source_record_ids": (
                            taxbase_lineage.get("source_record_id"),
                            band_d_lineage.get("source_record_id"),
                        ),
                        "source_cell_keys": source_cell_keys,
                        "source_row_keys": source_row_keys,
                        "component_measure_ids": (
                            taxbase_layout.get("measure_id"),
                            band_d_layout.get("measure_id"),
                        ),
                        "component_values": {
                            "taxbase_after_council_tax_support": taxbase_value,
                            "average_band_d_council_tax": band_d_value,
                        },
                        "source_component_values": {
                            "taxbase_after_council_tax_support": taxbase_value,
                            "average_band_d_council_tax": band_d_source_value,
                        },
                        "rollup": True,
                        "target_adjustment": (
                            "mhclg_taxbase_after_support_times_rounded_band_d_amount"
                        ),
                        "taxbase_period_value": taxbase_period.get("value"),
                        "band_d_period_value": band_d_period.get("value"),
                        "period_type": band_d_period.get("type"),
                        "schema_version": taxbase_row.get("schema_version"),
                    },
                )
            )
        return targets

    def _salary_sacrifice_relief_projection_targets(
        self,
        rows: Iterable[Mapping[str, Any]],
    ) -> list[TargetSpec]:
        if (
            "uk_pension_tax_relief.income_tax_relief_from_salary_sacrifice"
            not in self.concept_mappings
            and "uk_pension_tax_relief.nics_relief_from_salary_sacrifice"
            not in self.concept_mappings
        ):
            return []

        targets: list[TargetSpec] = []
        for row in rows:
            if not _is_salary_sacrifice_relief_fact(row):
                continue
            base_target = self._fact_to_target_spec(row)
            if base_target is None or base_target.period != _HMRC_RELIEF_BASE_YEAR:
                continue
            source_period = _mapping_value(row.get("period"))
            for year in _HMRC_RELIEF_PROJECTION_YEARS:
                factor = _HMRC_RELIEF_GROWTH ** (year - _HMRC_RELIEF_BASE_YEAR)
                metadata = {
                    **base_target.metadata,
                    "source_value": _numeric_value(row.get("value")),
                    "source_period_value": source_period.get("value"),
                    "target_base_year": _HMRC_RELIEF_BASE_YEAR,
                    "target_growth_rate": _HMRC_RELIEF_GROWTH,
                    "target_adjustment": "policyengine_salary_sacrifice_relief_growth_3_percent_from_2024_base",
                }
                targets.append(
                    replace(
                        base_target,
                        value=base_target.value * factor,
                        period=year,
                        metadata=metadata,
                    )
                )
        return targets

    def _ons_savings_interest_projection_targets(
        self,
        rows: Iterable[Mapping[str, Any]],
    ) -> list[TargetSpec]:
        if "uk_personal_income.savings_interest_income" not in self.concept_mappings:
            return []

        savings_rows = [row for row in rows if _is_ons_savings_interest_fact(row)]
        if not savings_rows:
            return []
        actual_years = {_arch_consumer_fact_period(row) for row in savings_rows}
        latest_row = max(savings_rows, key=_arch_consumer_fact_period)
        latest_year = _arch_consumer_fact_period(latest_row)
        base_target = self._fact_to_target_spec(latest_row)
        if base_target is None:
            return []

        period = _mapping_value(latest_row.get("period"))
        targets: list[TargetSpec] = []
        for year in _ONS_SAVINGS_INTEREST_PROJECTION_YEARS:
            if year <= latest_year or year in actual_years:
                continue
            metadata = {
                **base_target.metadata,
                "source_value": _numeric_value(latest_row.get("value")),
                "source_period_value": period.get("value"),
                "target_base_year": latest_year,
                "target_projection": "held_constant_from_latest_ons_haxv_actual",
                "target_adjustment": "policyengine_ons_savings_interest_held_constant_from_latest_actual",
            }
            targets.append(
                replace(
                    base_target,
                    period=year,
                    metadata=metadata,
                )
            )
        return targets

    def _obr_private_school_projection_targets(
        self,
        rows: Iterable[Mapping[str, Any]],
    ) -> list[TargetSpec]:
        if "isc.independent_school_pupil_count" not in self.concept_mappings:
            return []

        private_school_rows = [
            row for row in rows if _is_isc_private_school_pupil_count_fact(row)
        ]
        if not private_school_rows:
            return []
        latest_row = max(private_school_rows, key=_arch_consumer_fact_period)
        latest_year = _arch_consumer_fact_period(latest_row)
        source_period = _mapping_value(latest_row.get("period"))
        base_target = self._fact_to_target_spec(latest_row)
        if base_target is None:
            return []

        targets: list[TargetSpec] = []
        for year in _OBR_PRIVATE_SCHOOL_TARGET_YEARS:
            if year <= latest_year:
                continue
            source_value = _numeric_value(latest_row.get("value"))
            target_value = _round_to_nearest(source_value, 1_000)
            metadata = {
                **base_target.metadata,
                "source_value": source_value,
                "source_period_value": source_period.get("value"),
                "target_base_year": latest_year,
                "target_rounding_base": 1_000,
                "target_projection": "held_constant_from_latest_isc_census",
                "target_adjustment": "policyengine_static_private_school_count_rounded_to_1000",
                "target_source_label": "policyengine_uk_data_obr_static_target",
            }
            targets.append(
                replace(
                    base_target,
                    value=target_value,
                    period=year,
                    source="obr",
                    metadata=metadata,
                )
            )
        return targets

    def _obr_salary_sacrifice_static_targets(
        self,
        rows: Iterable[Mapping[str, Any]],
    ) -> list[TargetSpec]:
        targets: list[TargetSpec] = []
        targets.extend(self._obr_salary_sacrifice_user_targets(rows))
        targets.extend(self._obr_salary_sacrifice_ni_relief_targets(rows))
        return targets

    def _obr_salary_sacrifice_user_targets(
        self,
        rows: Iterable[Mapping[str, Any]],
    ) -> list[TargetSpec]:
        if "uk_pensions.pension_salary_sacrifice_employee_count" not in self.concept_mappings:
            return []

        targets: list[TargetSpec] = []
        for row in rows:
            if not _is_salary_sacrifice_user_count_fact(row):
                continue
            layout = _mapping_value(row.get("layout"))
            source_row_id = str(layout.get("source_row_id") or "")
            suffix = _SALARY_SACRIFICE_USER_SUFFIXES.get(source_row_id)
            if suffix is None:
                continue
            base_target = self._fact_to_target_spec(row)
            if base_target is None:
                continue
            source_period = _mapping_value(row.get("period"))
            source_value = _numeric_value(row.get("value"))
            for year in _OBR_SALARY_SACRIFICE_TARGET_YEARS:
                factor = _OBR_SALARY_SACRIFICE_HEADCOUNT_GROWTH ** (
                    year - _OBR_SALARY_SACRIFICE_BASE_YEAR
                )
                metadata = {
                    **base_target.metadata,
                    "source_value": source_value,
                    "source_period_value": source_period.get("value"),
                    "target_base_year": _OBR_SALARY_SACRIFICE_BASE_YEAR,
                    "target_growth_rate": _OBR_SALARY_SACRIFICE_HEADCOUNT_GROWTH,
                    "target_adjustment": "policyengine_salary_sacrifice_headcount_growth_2_4_percent_from_2024_base",
                    "target_source_label": "policyengine_uk_data_obr_static_target",
                }
                targets.append(
                    replace(
                        base_target,
                        name=f"obr/salary_sacrifice_users_{suffix}",
                        value=source_value * factor,
                        period=year,
                        source="obr",
                        metadata=metadata,
                    )
                )
        return targets

    def _obr_salary_sacrifice_ni_relief_targets(
        self,
        rows: Iterable[Mapping[str, Any]],
    ) -> list[TargetSpec]:
        if "uk_pension_tax_relief.nics_relief_from_salary_sacrifice" not in self.concept_mappings:
            return []

        targets: list[TargetSpec] = []
        for row in rows:
            if (
                _arch_consumer_fact_concept(row)
                != "uk_pension_tax_relief.nics_relief_from_salary_sacrifice"
            ):
                continue
            target_variable = _target_variable_for_arch_fact(
                self.concept_mappings[
                    "uk_pension_tax_relief.nics_relief_from_salary_sacrifice"
                ],
                row,
            )
            if target_variable not in {"ni_employee", "ni_employer"}:
                continue
            base_target = self._fact_to_target_spec(row)
            if base_target is None or base_target.period != _HMRC_RELIEF_BASE_YEAR:
                continue
            source_period = _mapping_value(row.get("period"))
            source_value = _numeric_value(row.get("value"))
            target_name = (
                "obr/salary_sacrifice_employee_ni_relief"
                if target_variable == "ni_employee"
                else "obr/salary_sacrifice_employer_ni_relief"
            )
            for year in _OBR_SALARY_SACRIFICE_TARGET_YEARS:
                factor = _HMRC_RELIEF_GROWTH ** (year - _HMRC_RELIEF_BASE_YEAR)
                metadata = {
                    **base_target.metadata,
                    "source_value": source_value,
                    "source_period_value": source_period.get("value"),
                    "target_base_year": _HMRC_RELIEF_BASE_YEAR,
                    "target_growth_rate": _HMRC_RELIEF_GROWTH,
                    "target_adjustment": "policyengine_salary_sacrifice_ni_relief_growth_3_percent_from_2024_base",
                    "target_source_label": "policyengine_uk_data_obr_static_target",
                }
                targets.append(
                    replace(
                        base_target,
                        name=target_name,
                        value=base_target.value * factor,
                        period=year,
                        source="obr",
                        metadata=metadata,
                    )
                )
        return targets

    def _ons_land_value_targets(
        self,
        rows: Iterable[Mapping[str, Any]],
    ) -> list[TargetSpec]:
        if "uk_wealth.land_value" not in self.concept_mappings:
            return []

        rows = list(rows)
        regional_profiles = _ons_regional_land_profiles(rows)
        total_regional_property_wealth = sum(
            profile.property_wealth for profile in regional_profiles.values()
        )
        targets: list[TargetSpec] = []
        for row in rows:
            if not _is_ons_total_land_value_fact(row):
                continue
            if _arch_consumer_fact_period(row) != _ONS_LAND_BASE_YEAR:
                continue

            geography = _mapping_value(row.get("geography"))
            source = _mapping_value(row.get("source"))
            observed_measure = _mapping_value(row.get("observed_measure"))
            concept_alignment = _mapping_value(row.get("concept_alignment"))
            lineage = _mapping_value(row.get("lineage"))
            period = _mapping_value(row.get("period"))
            source_geography_level = _microplex_geographic_level(geography)
            source_geography_id = geography.get("id")
            source_value = _numeric_value(row.get("value"))
            total_land_value = _round_to_nearest(
                source_value,
                _ONS_LAND_TOTAL_ROUNDING_BASE,
            )
            source_name = str(
                source.get("source_name")
                or observed_measure.get("source_name")
                or "arch"
            )
            source_table = source.get("source_table") or observed_measure.get(
                "source_table"
            )
            source_concept = concept_alignment.get("source_concept") or (
                observed_measure.get("source_concept")
            )
            source_cell_keys = tuple(lineage.get("source_cell_keys") or ())
            source_row_keys = tuple(lineage.get("source_row_keys") or ())
            source_record_id = lineage.get("source_record_id")

            value_by_variable = {
                "household_land_value": (
                    total_land_value * _ONS_LAND_HOUSEHOLD_SHARE
                ),
                "corporate_land_value": (
                    total_land_value * _ONS_LAND_CORPORATE_SHARE
                ),
                "land_value": total_land_value,
            }
            name_by_variable = {
                "household_land_value": "ons/household_land_value",
                "corporate_land_value": "ons/corporate_land_value",
                "land_value": "ons/land_value",
            }

            def land_metadata(variable: str, year: int) -> dict[str, object]:
                metadata: dict[str, object] = {
                    "variable": variable,
                    "geographic_level": "national",
                    "geo_code": "GBR",
                    "geo_name": _microplex_geography_name("GBR"),
                    "source_geographic_level": source_geography_level,
                    "source_geo_code": source_geography_id,
                    "concept": "uk_wealth.land_value",
                    "source_concept": source_concept,
                    "source_table": source_table,
                    "source_url": source.get("url"),
                    "source_record_id": source_record_id,
                    "source_cell_keys": source_cell_keys,
                    "source_row_keys": source_row_keys,
                    "forecast_vintage": source.get("vintage"),
                    "period_type": period.get("type"),
                    "schema_version": row.get("schema_version"),
                    "source_value": source_value,
                    "source_period_value": period.get("value"),
                    "target_base_year": _ONS_LAND_BASE_YEAR,
                    "target_total_land_value": total_land_value,
                    "target_rounding_base": _ONS_LAND_TOTAL_ROUNDING_BASE,
                    "target_adjustment": "policyengine_2024_total_land_rounded_to_100bn_and_held_constant",
                }
                if variable != "land_value":
                    metadata.update(
                        {
                            "target_share_base_year": _ONS_LAND_SHARE_BASE_YEAR,
                            "target_sector_share": (
                                _ONS_LAND_HOUSEHOLD_SHARE
                                if variable == "household_land_value"
                                else _ONS_LAND_CORPORATE_SHARE
                            ),
                            "target_split": "policyengine_2020_household_corporate_land_shares",
                        }
                    )
                if year != _ONS_LAND_BASE_YEAR:
                    metadata["target_projection"] = (
                        "held_constant_from_2024_ons_total_land_value"
                    )
                return metadata

            for year in _ONS_LAND_TARGET_YEARS:
                for variable in (
                    "household_land_value",
                    "corporate_land_value",
                    "land_value",
                ):
                    metadata = land_metadata(variable, year)

                    targets.append(
                        TargetSpec(
                            name=name_by_variable[variable],
                            entity=EntityType.HOUSEHOLD,
                            value=value_by_variable[variable],
                            period=year,
                            measure=variable,
                            aggregation=TargetAggregation.SUM,
                            filters=(),
                            source=source_name,
                            units=observed_measure.get("unit"),
                            metadata=metadata,
                        )
                    )
                if total_regional_property_wealth <= 0:
                    continue
                household_value = value_by_variable["household_land_value"]
                for profile in regional_profiles.values():
                    regional_share = (
                        profile.property_wealth / total_regional_property_wealth
                    )
                    profile_rows = (
                        profile.avg_house_price_row,
                        profile.dwellings_row,
                    )
                    profile_record_ids = tuple(
                        _mapping_value(component.get("lineage")).get(
                            "source_record_id"
                        )
                        for component in profile_rows
                    )
                    profile_cell_keys = tuple(
                        cell_key
                        for component in profile_rows
                        for cell_key in (
                            _mapping_value(component.get("lineage")).get(
                                "source_cell_keys"
                            )
                            or ()
                        )
                    )
                    profile_row_keys = tuple(
                        row_key
                        for component in profile_rows
                        for row_key in (
                            _mapping_value(component.get("lineage")).get(
                                "source_row_keys"
                            )
                            or ()
                        )
                    )
                    metadata = land_metadata("household_land_value", year)
                    metadata.update(
                        {
                            "geographic_level": "region",
                            "geo_code": None,
                            "geo_name": profile.region,
                            "source_record_ids": (
                                source_record_id,
                                *profile_record_ids,
                            ),
                            "source_cell_keys": (
                                *source_cell_keys,
                                *profile_cell_keys,
                            ),
                            "source_row_keys": (
                                *source_row_keys,
                                *profile_row_keys,
                            ),
                            "target_regional_share": regional_share,
                            "target_regional_profile": (
                                "policyengine_uk_data_regional_land_values_csv"
                            ),
                            "target_regional_profile_formula": (
                                "avg_house_price_times_dwellings_share_of_total"
                            ),
                            "target_region_property_wealth": profile.property_wealth,
                            "target_region_avg_house_price": profile.avg_house_price,
                            "target_region_dwellings": profile.dwellings,
                            "target_regional_profile_period": 2025,
                        }
                    )
                    targets.append(
                        TargetSpec(
                            name=f"ons/household_land_value/{profile.region}",
                            entity=EntityType.HOUSEHOLD,
                            value=household_value * regional_share,
                            period=year,
                            measure="household_land_value",
                            aggregation=TargetAggregation.SUM,
                            filters=(),
                            source=source_name,
                            units=observed_measure.get("unit"),
                            metadata=metadata,
                        )
                    )
        return targets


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
    if period.get("type") in {"fiscal_year", "tax_year"} and isinstance(value, str):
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


_UK_COUNTRY_GSS_TO_MICROPLEX = {
    "E92000001": "ENGLAND",
    "S92000003": "SCOTLAND",
    "W92000004": "WALES",
    "N92000002": "NORTHERN_IRELAND",
}

_UK_COUNTRY_GSS_TO_NAME = {
    "E92000001": "England",
    "S92000003": "Scotland",
    "W92000004": "Wales",
    "N92000002": "Northern Ireland",
}

_UK_REGION_GSS_TO_MICROPLEX = {
    "E12000001": "NORTH_EAST",
    "E12000002": "NORTH_WEST",
    "E12000003": "YORKSHIRE",
    "E12000004": "EAST_MIDLANDS",
    "E12000005": "WEST_MIDLANDS",
    "E12000006": "EAST_OF_ENGLAND",
    "E12000007": "LONDON",
    "E12000008": "SOUTH_EAST",
    "E12000009": "SOUTH_WEST",
    "S92000003": "SCOTLAND",
    "W92000004": "WALES",
}

_UK_REGION_GSS_TO_NAME = {
    "E12000001": "North East",
    "E12000002": "North West",
    "E12000003": "Yorkshire and the Humber",
    "E12000004": "East Midlands",
    "E12000005": "West Midlands",
    "E12000006": "East of England",
    "E12000007": "London",
    "E12000008": "South East",
    "E12000009": "South West",
    "S92000003": "Scotland",
    "W92000004": "Wales",
}

_UK_LOCAL_AUTHORITY_GSS_TO_MICROPLEX = {
    # PE-UK currently calibrates to local_authorities_2021.csv codes. MHCLG's
    # 2026 council-tax table has newer South Yorkshire authority codes.
    "E08000038": "E08000016",
    "E08000039": "E08000019",
}

_UK_COUNTRY_TO_TARGET_SLUG = {
    "E92000001": "england",
    "S92000003": "scotland",
    "W92000004": "wales",
    "N92000002": "northern_ireland",
}

_STUDENT_LOAN_PLAN_VALUES = {
    "plan_1": "PLAN_1",
    "plan_2": "PLAN_2",
    "plan_5": "PLAN_5",
    "postgraduate": "POSTGRADUATE",
}

_SLC_REPAYMENT_ROLLUP_COMPONENTS = {
    "plan_2_full_time",
    "plan_2_part_time",
    "postgraduate_masters",
    "postgraduate_doctoral",
    "plan_5_full_time",
    "plan_5_part_time",
}

_UC_FAMILY_TYPE_VALUES = {
    "single_no_children": "SINGLE",
    "single_with_children": "LONE_PARENT",
    "couple_no_children": "COUPLE_NO_CHILDREN",
    "couple_with_children": "COUPLE_WITH_CHILDREN",
}

_HOUSEHOLD_TYPE_TARGET_NAMES = {
    "lone_under_65": "ons/lone_households_under_65",
    "lone_65_or_over": "ons/lone_households_over_65",
    "unrelated_adults": "ons/unrelated_adult_households",
    "couple_no_children": "ons/couple_no_children_households",
    "couple_1_to_2_dependent_children": "ons/couple_under_3_children_households",
    "couple_3_plus_dependent_children": "ons/couple_3_plus_children_households",
    "couple_non_dependent_children_only": (
        "ons/couple_non_dependent_children_only_households"
    ),
    "lone_parent_dependent_children": "ons/lone_parent_dependent_children_households",
    "lone_parent_non_dependent_children_only": (
        "ons/lone_parent_non_dependent_children_households"
    ),
    "multi_family": "ons/multi_family_households",
}

_NTS_TARGET_HOUSEHOLD_BASE = 29_600_000
_EHS_SOCIAL_RENT_WEEKS_PER_YEAR = 52
_EHS_SOCIAL_RENT_HOUSEHOLD_BASE = 5_000_000
_PRHI_PRIVATE_RENT_MONTHS_PER_YEAR = 12
_PRHI_PRIVATE_RENT_HOUSEHOLD_BASE = 5_400_000
_HMRC_RELIEF_BASE_YEAR = 2024
_HMRC_RELIEF_GROWTH = 1.03
_HMRC_RELIEF_PROJECTION_YEARS = range(2025, 2032)
_ONS_SAVINGS_INTEREST_PROJECTION_YEARS = range(2026, 2030)
_OBR_PRIVATE_SCHOOL_TARGET_YEARS = range(2025, 2032)
_OBR_SALARY_SACRIFICE_BASE_YEAR = 2024
_OBR_SALARY_SACRIFICE_HEADCOUNT_GROWTH = 1.024
_OBR_SALARY_SACRIFICE_TARGET_YEARS = range(2024, 2032)
_SALARY_SACRIFICE_USER_SUFFIXES = {
    "all_users": "total",
    "above_2000": "above_cap",
    "at_or_below_2000": "below_cap",
}
_ONS_LAND_BASE_YEAR = 2024
_ONS_LAND_TARGET_YEARS = range(2024, 2027)
_ONS_LAND_TOTAL_ROUNDING_BASE = 100_000_000_000
_ONS_LAND_SHARE_BASE_YEAR = 2020
_ONS_LAND_2020_HOUSEHOLD = 4_309_138_000_000
_ONS_LAND_2020_CORPORATE = 1_757_818_000_000
_ONS_LAND_2020_TOTAL = _ONS_LAND_2020_HOUSEHOLD + _ONS_LAND_2020_CORPORATE
_ONS_LAND_HOUSEHOLD_SHARE = _ONS_LAND_2020_HOUSEHOLD / _ONS_LAND_2020_TOTAL
_ONS_LAND_CORPORATE_SHARE = _ONS_LAND_2020_CORPORATE / _ONS_LAND_2020_TOTAL


def _microplex_geography_code(
    geography_level: str,
    geography_id: object,
) -> object:
    if geography_level == "country":
        return _UK_COUNTRY_GSS_TO_MICROPLEX.get(str(geography_id), geography_id)
    if geography_level == "region":
        return _UK_REGION_GSS_TO_MICROPLEX.get(str(geography_id), geography_id)
    if geography_level == "local_authority":
        return _UK_LOCAL_AUTHORITY_GSS_TO_MICROPLEX.get(
            str(geography_id),
            geography_id,
        )
    return geography_id


def _microplex_geography_name(geography_id: object) -> str | None:
    return _UK_COUNTRY_GSS_TO_NAME.get(str(geography_id)) or _UK_REGION_GSS_TO_NAME.get(
        str(geography_id)
    )


def _microplex_geography_name_from_source(
    geography: Mapping[str, Any],
) -> object:
    geography_id = geography.get("id")
    source_name = geography.get("name")
    if source_name and source_name != geography_id:
        return source_name
    return _microplex_geography_name(geography_id)


def _geography_filters(
    geography_level: str,
    geography_id: object,
) -> tuple[TargetFilter, ...]:
    if not geography_id or geography_level == "national":
        return ()
    if geography_level not in {"country", "region", "constituency", "local_authority"}:
        return ()
    return (
        TargetFilter(
            feature=geography_level,
            operator="==",
            value=_microplex_geography_code(geography_level, geography_id),
        ),
    )


def _target_geography_for_arch_fact(
    mapping: UKArchConceptMapping,
    source_geography_level: str,
    source_geography_id: object,
) -> tuple[str, object]:
    if mapping.name in {
        "nts/household_vehicle_availability",
        "housing/rent_social",
    }:
        return "national", "GBR"
    return source_geography_level, source_geography_id


def _target_geography_name_for_arch_fact(
    mapping: UKArchConceptMapping,
    source_geography: Mapping[str, Any],
    target_geography_id: object,
) -> object:
    if mapping.name in {
        "nts/household_vehicle_availability",
        "housing/rent_social",
    }:
        return _microplex_geography_name(target_geography_id)
    return _microplex_geography_name_from_source(source_geography)


def _target_source_for_arch_fact(
    mapping: UKArchConceptMapping,
    source_name: str,
) -> str:
    if mapping.name == "nts/household_vehicle_availability":
        return "nts"
    if mapping.name in {"housing/rent_private", "housing/rent_social"}:
        return "ehs"
    if mapping.name == "ons/council_tax_band_d":
        return "ons"
    return source_name


def _target_units_for_arch_fact(
    mapping: UKArchConceptMapping,
    source_units: object,
) -> object:
    if mapping.name == "nts/household_vehicle_availability":
        return "count"
    if mapping.name in {"housing/rent_private", "housing/rent_social"}:
        return "gbp"
    return source_units


_DWP_BENEFIT_CLAIMANT_PROFILES = {
    ("dwp.benefit_claimants_by_benefit_type", "employment_and_support_allowance"): _DWPBenefitClaimantProfile(
        "dwp/esa_claimants",
        "esa",
        EntityType.BENEFIT_UNIT,
    ),
    ("dwp.benefit_claimants_by_benefit_type", "jobseekers_allowance"): _DWPBenefitClaimantProfile(
        "dwp/jsa_claimants",
        "jsa_contrib",
        EntityType.PERSON,
    ),
    ("dwp.employment_and_support_allowance_claimants_by_claim_type", "contributions_based"): _DWPBenefitClaimantProfile(
        "dwp/esa_contrib_claimants",
        "esa_contrib",
        EntityType.PERSON,
    ),
    ("dwp.employment_and_support_allowance_claimants_by_claim_type", "income_related"): _DWPBenefitClaimantProfile(
        "dwp/esa_income_claimants",
        "esa_income",
        EntityType.BENEFIT_UNIT,
    ),
}

_DWP_TWO_CHILD_LIMIT_CHILD_COUNT_SUFFIXES = {
    "3": "3",
    "4": "4",
    "5": "5",
    "6_plus": "6",
}

_DWP_TWO_CHILD_LIMIT_PROFILES: Mapping[
    tuple[str, str],
    _DWPTwoChildLimitProfile,
] = {
    (
        "dwp.universal_credit_households_affected_by_two_child_limit_policy",
        "households",
    ): _DWPTwoChildLimitProfile(
        "dwp/uc/two_child_limit/households_affected",
        "uc_is_child_limit_affected",
        EntityType.HOUSEHOLD,
    ),
    (
        "dwp.children_within_universal_credit_households_affected_by_two_child_limit_policy",
        "children_within_households",
    ): _DWPTwoChildLimitProfile(
        "dwp/uc/two_child_limit/children_in_affected_households",
        "is_child",
        EntityType.PERSON,
    ),
    (
        "dwp.children_affected_by_two_child_limit_policy",
        "affected_children",
    ): _DWPTwoChildLimitProfile(
        "dwp/uc/two_child_limit/children_affected",
        "uc_is_child_limit_affected",
        EntityType.PERSON,
    ),
    **{
        (
            "dwp.universal_credit_households_affected_by_two_child_limit_policy_by_children_in_household",
            f"households_{source_suffix}_children",
        ): _DWPTwoChildLimitProfile(
            f"dwp/uc/two_child_limit/{target_suffix}_children_households",
            "uc_is_child_limit_affected",
            EntityType.HOUSEHOLD,
        )
        for source_suffix, target_suffix in _DWP_TWO_CHILD_LIMIT_CHILD_COUNT_SUFFIXES.items()
    },
    **{
        (
            "dwp.children_within_universal_credit_households_affected_by_two_child_limit_policy_by_children_in_household",
            f"children_within_households_{source_suffix}_children",
        ): _DWPTwoChildLimitProfile(
            f"dwp/uc/two_child_limit/{target_suffix}_children_households_total_children",
            "is_child",
            EntityType.PERSON,
        )
        for source_suffix, target_suffix in _DWP_TWO_CHILD_LIMIT_CHILD_COUNT_SUFFIXES.items()
    },
    (
        "dwp.universal_credit_households_affected_by_two_child_limit_policy_by_health_disability_entitlement",
        "claimant_pip",
    ): _DWPTwoChildLimitProfile(
        "dwp/uc/two_child_limit/adult_pip_households",
        "pip",
        EntityType.HOUSEHOLD,
    ),
    (
        "dwp.children_within_universal_credit_households_affected_by_two_child_limit_policy_by_health_disability_entitlement",
        "claimant_pip",
    ): _DWPTwoChildLimitProfile(
        "dwp/uc/two_child_limit/adult_pip_children",
        "is_child",
        EntityType.PERSON,
    ),
    (
        "dwp.universal_credit_households_affected_by_two_child_limit_policy_by_health_disability_entitlement",
        "disabled_child_element",
    ): _DWPTwoChildLimitProfile(
        "dwp/uc/two_child_limit/disabled_child_element_households",
        "uc_individual_disabled_child_element",
        EntityType.HOUSEHOLD,
    ),
    (
        "dwp.children_within_universal_credit_households_affected_by_two_child_limit_policy_by_health_disability_entitlement",
        "disabled_child_element",
    ): _DWPTwoChildLimitProfile(
        "dwp/uc/two_child_limit/disabled_child_element_children",
        "is_child",
        EntityType.PERSON,
    ),
}

_DWP_TWO_CHILD_LIMIT_CONCEPTS = frozenset(
    {
        "uk_universal_credit.two_child_limit_households",
        "uk_universal_credit.two_child_limit_children_within_households",
        "uk_universal_credit.two_child_limit_affected_children",
    }
)


def _is_supported_arch_fact(
    mapping: UKArchConceptMapping,
    row: Mapping[str, Any],
) -> bool:
    if mapping.name == "ons/land_value":
        return False
    if mapping.name == "dwp/benefit_claimants":
        return _dwp_benefit_claimant_profile(row) is not None
    if mapping.name == "dwp/benefit_capped_households":
        layout = _mapping_value(row.get("layout"))
        return str(layout.get("measure_id")) == "total" or (
            _is_benefit_cap_total_reduction_rollup_component(row)
        )
    if mapping.name == "dwp/uc/two_child_limit":
        return _dwp_two_child_limit_profile(row) is not None
    return True


def _is_salary_sacrifice_relief_fact(row: Mapping[str, Any]) -> bool:
    return _arch_consumer_fact_concept(row) in {
        "uk_pension_tax_relief.income_tax_relief_from_salary_sacrifice",
        "uk_pension_tax_relief.nics_relief_from_salary_sacrifice",
    }


def _is_salary_sacrifice_user_count_fact(row: Mapping[str, Any]) -> bool:
    if _arch_consumer_fact_concept(row) != "uk_pensions.pension_salary_sacrifice_employee_count":
        return False
    layout = _mapping_value(row.get("layout"))
    return str(layout.get("source_row_id") or "") in _SALARY_SACRIFICE_USER_SUFFIXES


def _is_isc_private_school_pupil_count_fact(row: Mapping[str, Any]) -> bool:
    if _arch_consumer_fact_concept(row) != "isc.independent_school_pupil_count":
        return False
    layout = _mapping_value(row.get("layout"))
    return str(layout.get("measure_id") or "") in {"pupil_count", "pupils"}


def _is_ons_savings_interest_fact(row: Mapping[str, Any]) -> bool:
    if _arch_consumer_fact_concept(row) != "uk_personal_income.savings_interest_income":
        return False
    if _arch_fact_source_name(row) != "ons":
        return False
    layout = _mapping_value(row.get("layout"))
    return layout.get("source_row_id") == "haxv" and layout.get("measure_id") == "amount"


def _is_ons_total_land_value_fact(row: Mapping[str, Any]) -> bool:
    if _arch_consumer_fact_concept(row) != "uk_wealth.land_value":
        return False
    layout = _mapping_value(row.get("layout"))
    geography = _mapping_value(row.get("geography"))
    return (
        layout.get("source_row_id") == "total_economy"
        and layout.get("measure_id") == "land_value"
        and geography.get("id") == "GBR"
    )


def _is_ons_regional_land_profile_fact(row: Mapping[str, Any]) -> bool:
    if _arch_consumer_fact_concept(row) not in {
        "uk_land_profile.average_house_price",
        "uk_land_profile.dwelling_count",
    }:
        return False
    layout = _mapping_value(row.get("layout"))
    if layout.get("record_set_id") == "ons.cy2025.policyengine_uk_regional_land_profile":
        return True
    source = _mapping_value(row.get("source"))
    observed_measure = _mapping_value(row.get("observed_measure"))
    source_table = source.get("source_table") or observed_measure.get("source_table")
    return "regional_land_values.csv profile" in str(source_table)


def _ons_regional_land_profiles(
    rows: Iterable[Mapping[str, Any]],
) -> dict[str, _ONSRegionalLandProfile]:
    components: dict[str, dict[str, Mapping[str, Any]]] = {}
    for row in rows:
        if not _is_ons_regional_land_profile_fact(row):
            continue
        layout = _mapping_value(row.get("layout"))
        region = str(layout.get("source_row_id") or "")
        measure_id = str(layout.get("measure_id") or "")
        if not region or measure_id not in {"avg_house_price", "dwellings"}:
            continue
        components.setdefault(region, {})[measure_id] = row

    profiles: dict[str, _ONSRegionalLandProfile] = {}
    for region, region_components in components.items():
        avg_house_price_row = region_components.get("avg_house_price")
        dwellings_row = region_components.get("dwellings")
        if avg_house_price_row is None or dwellings_row is None:
            continue
        profiles[region] = _ONSRegionalLandProfile(
            region=region,
            avg_house_price=_numeric_value(avg_house_price_row.get("value")),
            dwellings=_numeric_value(dwellings_row.get("value")),
            avg_house_price_row=avg_house_price_row,
            dwellings_row=dwellings_row,
        )
    return profiles


def _is_mhclg_council_taxbase_after_support_fact(
    row: Mapping[str, Any],
) -> bool:
    if (
        _arch_consumer_fact_concept(row)
        != "uk_housing.council_taxbase_after_council_tax_support"
    ):
        return False
    if _arch_fact_source_name(row) != "mhclg":
        return False
    layout = _mapping_value(row.get("layout"))
    geography = _mapping_value(row.get("geography"))
    return (
        layout.get("measure_id") == "taxbase_after_council_tax_support"
        and geography.get("level") == "local_authority"
    )


def _is_mhclg_average_band_d_council_tax_fact(
    row: Mapping[str, Any],
) -> bool:
    if _arch_consumer_fact_concept(row) != "uk_housing.average_band_d_council_tax":
        return False
    if _arch_fact_source_name(row) != "mhclg":
        return False
    layout = _mapping_value(row.get("layout"))
    geography = _mapping_value(row.get("geography"))
    return (
        layout.get("measure_id") == "average_band_d"
        and geography.get("level") == "local_authority"
    )


def _arch_fact_source_name(row: Mapping[str, Any]) -> str | None:
    source = _mapping_value(row.get("source"))
    observed_measure = _mapping_value(row.get("observed_measure"))
    source_name = source.get("source_name") or observed_measure.get("source_name")
    return str(source_name) if source_name is not None else None


def _dwp_benefit_claimant_profile(
    row: Mapping[str, Any],
) -> _DWPBenefitClaimantProfile | None:
    concept_alignment = _mapping_value(row.get("concept_alignment"))
    layout = _mapping_value(row.get("layout"))
    key = (
        str(concept_alignment.get("source_concept")),
        str(layout.get("source_row_id")),
    )
    return _DWP_BENEFIT_CLAIMANT_PROFILES.get(key)


def _dwp_two_child_limit_profile(
    row: Mapping[str, Any],
) -> _DWPTwoChildLimitProfile | None:
    concept_alignment = _mapping_value(row.get("concept_alignment"))
    layout = _mapping_value(row.get("layout"))
    key = (
        str(concept_alignment.get("source_concept")),
        str(layout.get("measure_id")),
    )
    return _DWP_TWO_CHILD_LIMIT_PROFILES.get(key)


def _constraint_filters(
    row: Mapping[str, Any],
    target_variable: str,
) -> tuple[TargetFilter, ...]:
    concept = _arch_consumer_fact_concept(row)
    universe_constraints = _mapping_value(row.get("universe_constraints"))
    filters: list[TargetFilter] = []
    age_filters: list[TargetFilter] = []
    income_band_filters: list[TargetFilter] = []
    amount_filters: list[TargetFilter] = []
    uc_payment_filters: list[TargetFilter] = []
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
        elif variable == "household.car_or_van_count":
            filters.append(
                TargetFilter(
                    feature="num_vehicles",
                    operator=str(operator),
                    value=value,
                )
            )
        elif (
            variable == "housing.tenure"
            and operator == "=="
        ):
            if value == "private_rent":
                filters.append(
                    TargetFilter(
                        feature="tenure_type",
                        operator="==",
                        value="RENT_PRIVATELY",
                    )
                )
            elif value == "social_rent":
                filters.append(
                    TargetFilter(
                        feature="tenure_type",
                        operator="in",
                        value=("RENT_FROM_COUNCIL", "RENT_FROM_HA"),
                    )
                )
        elif (
            variable == "school.sector"
            and operator == "=="
            and value == "independent"
            and target_variable == "attends_private_school"
        ):
            filters.append(TargetFilter(feature=target_variable, operator="==", value=True))
        elif (
            variable == "uk_student_loans.repayment_plan"
            and operator == "=="
            and target_variable in {"student_loan_plan", "student_loan_repayment"}
        ):
            filters.append(
                TargetFilter(
                    feature="student_loan_plan",
                    operator="==",
                    value=_student_loan_plan_value(str(value)),
                )
            )
        elif (
            variable == "uk_student_loans.borrower_status"
            and operator == "=="
            and value == "above_repayment_threshold"
            and target_variable == "student_loan_plan"
        ):
            filters.append(
                TargetFilter(
                    feature="student_loan_repayments",
                    operator=">",
                    value=0,
                )
            )
        elif variable == "council_tax_band" and operator == "==":
            filters.append(
                TargetFilter(
                    feature="council_tax_band",
                    operator="==",
                    value=value,
                )
            )
        elif variable == "person.age":
            age_filters.append(
                TargetFilter(
                    feature="age",
                    operator=str(operator),
                    value=value,
                )
            )
        elif variable == "person.gender" and operator == "==":
            filters.append(
                TargetFilter(
                    feature="gender",
                    operator="==",
                    value=str(value).upper(),
                )
            )
        elif variable == "total_income":
            income_band_filters.append(
                TargetFilter(
                    feature="total_income",
                    operator=str(operator),
                    value=value,
                )
            )
        elif variable == "tenure_type" and operator == "==":
            if value == "SOCIAL_RENT":
                filters.append(
                    TargetFilter(
                        feature="tenure_type",
                        operator="in",
                        value=("RENT_FROM_COUNCIL", "RENT_FROM_HA"),
                    )
                )
            else:
                filters.append(
                    TargetFilter(
                        feature="tenure_type",
                        operator="==",
                        value=value,
                    )
                )
        elif variable == "uk_households.household_type" and operator == "==":
            filters.extend(_household_type_filters(str(value)))
        elif (
            variable
            == "uk_personal_independence_payment.daily_living_award_status"
            and operator == "=="
            and target_variable == "pip_dl_category"
        ):
            filters.append(
                TargetFilter(
                    feature="pip_dl_category",
                    operator="==",
                    value=str(value).upper(),
                )
            )
        elif variable == "uk_universal_credit.monthly_award_amount":
            target_filter = _uc_payment_amount_filter(operator, value)
            if target_filter is not None:
                uc_payment_filters.append(target_filter)
        elif variable == "uk_universal_credit.family_type" and operator == "==":
            family_type = _UC_FAMILY_TYPE_VALUES.get(str(value))
            if family_type is not None:
                filters.append(
                    TargetFilter(
                        feature="family_type",
                        operator="==",
                        value=family_type,
                    )
                )
        elif (
            variable == "uk_universal_credit.two_child_limit_status"
            and operator == "=="
            and value == "not_receiving_child_element"
            and concept in _DWP_TWO_CHILD_LIMIT_CONCEPTS
        ):
            filters.extend(
                (
                    TargetFilter(
                        feature="universal_credit",
                        operator=">",
                        value=0,
                    ),
                    TargetFilter(
                        feature="uc_is_child_limit_affected",
                        operator=">",
                        value=0,
                    ),
                )
            )
        elif (
            variable == "uk_household.dependent_child_count_category"
            and operator == "=="
            and concept in _DWP_TWO_CHILD_LIMIT_CONCEPTS
        ):
            if value == "6_plus":
                filters.append(
                    TargetFilter(feature="num_children", operator=">=", value=6)
                )
            elif isinstance(value, int):
                filters.append(
                    TargetFilter(feature="num_children", operator="==", value=value)
                )
        elif (
            variable == "uk_universal_credit.health_disability_entitlement"
            and operator == "=="
            and concept in _DWP_TWO_CHILD_LIMIT_CONCEPTS
        ):
            if value == "claimant_pip":
                filters.append(TargetFilter(feature="pip", operator=">", value=0))
            elif value == "disabled_child_element":
                filters.append(
                    TargetFilter(
                        feature="uc_individual_disabled_child_element",
                        operator=">",
                        value=0,
                    )
                )
    if concept in {
        "uk_student_support.maintenance_loan_recipients",
        "uk_student_support.targeted_support_recipients",
    }:
        filters.append(TargetFilter(feature=target_variable, operator=">", value=0))
    if concept in _SPI_RECIPIENT_CONCEPTS:
        filters.append(TargetFilter(feature=target_variable, operator=">", value=0))
    if concept == "uk_demographics.live_birth_count":
        age_filters.extend(
            (
                TargetFilter(feature="age", operator=">=", value=0),
                TargetFilter(feature="age", operator="<", value=1),
            )
        )
    if concept == "uk_social_security.benefit_claimants" and (
        _dwp_benefit_claimant_profile(row) is not None
    ):
        filters.append(TargetFilter(feature=target_variable, operator=">", value=0))
    if concept == "uk_benefit_cap.capped_universal_credit_households":
        layout = _mapping_value(row.get("layout"))
        if str(layout.get("measure_id")) == "total":
            filters.append(TargetFilter(feature=target_variable, operator=">", value=0))
    if concept in _DWP_TWO_CHILD_LIMIT_CONCEPTS and target_variable == "is_child":
        filters.append(TargetFilter(feature="is_child", operator="==", value=True))
    age_filters.sort(key=_age_filter_sort_key)
    income_band_filters.sort(key=_income_band_filter_sort_key)
    uc_payment_filters.sort(key=_uc_payment_filter_sort_key)
    return (
        *age_filters,
        *income_band_filters,
        *uc_payment_filters,
        *filters,
        *amount_filters,
    )


_SPI_RECIPIENT_CONCEPTS = frozenset(
    {
        "uk_personal_income.self_employment_income_recipients",
        "uk_personal_income.employment_income_recipients",
        "uk_personal_income.state_pension_recipients",
        "uk_personal_income.private_pension_income_recipients",
        "uk_personal_income.property_income_recipients",
        "uk_personal_income.dividend_income_recipients",
    }
)


def _income_band_filter_sort_key(target_filter: TargetFilter) -> tuple[int, str]:
    lower_bound_operators = {">", ">="}
    sort_group = 0 if str(target_filter.operator.value) in lower_bound_operators else 1
    return (sort_group, str(target_filter.operator.value))


def _age_filter_sort_key(target_filter: TargetFilter) -> tuple[int, str]:
    return _income_band_filter_sort_key(target_filter)


def _uc_payment_filter_sort_key(target_filter: TargetFilter) -> tuple[int, str]:
    lower_bound_operators = {">", ">="}
    sort_group = 0 if str(target_filter.operator.value) in lower_bound_operators else 1
    return (sort_group, str(target_filter.operator.value))


def _uc_payment_amount_filter(
    operator: object,
    value: object,
) -> TargetFilter | None:
    if not isinstance(value, int | float):
        return None
    monthly_value = float(value)
    if operator == ">":
        return TargetFilter(
            feature="universal_credit",
            operator=">=",
            value=(monthly_value + 0.01) * 12,
        )
    if operator == ">=":
        return TargetFilter(
            feature="universal_credit",
            operator=">=",
            value=monthly_value * 12,
        )
    if operator in {"<", "<="}:
        return TargetFilter(
            feature="universal_credit",
            operator="<",
            value=monthly_value * 12,
        )
    return None


def _household_type_filters(source_row_id: str) -> tuple[TargetFilter, ...]:
    profiles: dict[str, tuple[TargetFilter, ...]] = {
        "lone_under_65": (
            TargetFilter(feature="family_type", operator="==", value="SINGLE"),
            TargetFilter(feature="num_children", operator="==", value=0),
            TargetFilter(feature="age", operator="<", value=65),
        ),
        "lone_65_or_over": (
            TargetFilter(feature="family_type", operator="==", value="SINGLE"),
            TargetFilter(feature="num_children", operator="==", value=0),
            TargetFilter(feature="age", operator=">=", value=65),
        ),
        "unrelated_adults": (
            TargetFilter(feature="family_type", operator="==", value="SINGLE"),
            TargetFilter(feature="num_children", operator="==", value=0),
            TargetFilter(feature="household_person_count", operator=">", value=1),
        ),
        "couple_no_children": (
            TargetFilter(
                feature="family_type",
                operator="==",
                value="COUPLE_NO_CHILDREN",
            ),
        ),
        "couple_1_to_2_dependent_children": (
            TargetFilter(
                feature="family_type",
                operator="==",
                value="COUPLE_WITH_CHILDREN",
            ),
            TargetFilter(feature="num_children", operator=">=", value=1),
            TargetFilter(feature="num_children", operator="<=", value=2),
        ),
        "couple_3_plus_dependent_children": (
            TargetFilter(
                feature="family_type",
                operator="==",
                value="COUPLE_WITH_CHILDREN",
            ),
            TargetFilter(feature="num_children", operator=">=", value=3),
        ),
        "couple_non_dependent_children_only": (
            TargetFilter(
                feature="family_type",
                operator="==",
                value="COUPLE_NO_CHILDREN",
            ),
            TargetFilter(feature="household_person_count", operator=">", value=2),
        ),
        "lone_parent_dependent_children": (
            TargetFilter(feature="family_type", operator="==", value="LONE_PARENT"),
            TargetFilter(feature="num_children", operator=">", value=0),
        ),
        "lone_parent_non_dependent_children_only": (
            TargetFilter(feature="family_type", operator="==", value="SINGLE"),
            TargetFilter(feature="num_children", operator="==", value=0),
            TargetFilter(feature="household_person_count", operator=">", value=1),
            TargetFilter(feature="age", operator=">=", value=40),
        ),
        "multi_family": (
            TargetFilter(feature="household_num_benunits", operator=">", value=1),
        ),
    }
    return profiles.get(source_row_id, ())


def _target_variable_for_arch_fact(
    mapping: UKArchConceptMapping,
    row: Mapping[str, Any],
) -> str:
    layout = _mapping_value(row.get("layout"))
    if mapping.name == "dwp/benefit_claimants":
        profile = _dwp_benefit_claimant_profile(row)
        if profile is not None:
            return profile.variable
    if mapping.name == "dwp/uc/two_child_limit":
        profile = _dwp_two_child_limit_profile(row)
        if profile is not None:
            return profile.variable
    if mapping.name in {
        "slc/targeted_support_recipients",
        "slc/targeted_support_spend",
    }:
        variables = {
            "adult_dependants_grant": "adult_dependants_grant",
            "parents_learning_allowance": "parents_learning_allowance",
        }
        return variables.get(str(layout.get("source_row_id")), mapping.variable)
    if mapping.name != "hmrc/salary_sacrifice_nics_relief":
        return mapping.variable
    source_row_id = str(layout.get("source_row_id"))
    if source_row_id == "class_1_secondary_employer":
        return "ni_employer"
    return "ni_employee"


def _target_entity_for_arch_fact(
    mapping: UKArchConceptMapping,
    row: Mapping[str, Any],
    target_variable: str,
) -> EntityType:
    if mapping.name == "dwp/benefit_claimants":
        profile = _dwp_benefit_claimant_profile(row)
        if profile is not None:
            return profile.entity
    if mapping.name == "dwp/uc/two_child_limit":
        profile = _dwp_two_child_limit_profile(row)
        if profile is not None:
            return profile.entity
    return mapping.entity


def _target_name_for_arch_fact(
    base_name: str,
    geography_id: object,
    row: Mapping[str, Any],
    target_variable: str,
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
        if base_name == "slc/borrowers_liable":
            layout = _mapping_value(row.get("layout"))
            plan = str(layout.get("source_row_id"))
            return f"slc/{plan}_borrowers_liable"
        if base_name == "slc/borrowers_above_threshold":
            layout = _mapping_value(row.get("layout"))
            plan = str(layout.get("source_row_id"))
            return f"slc/{plan}_borrowers_above_threshold"
        if base_name == "slc/targeted_support_recipients":
            layout = _mapping_value(row.get("layout"))
            source_row_id = str(layout.get("source_row_id"))
            return f"slc/{source_row_id}_recipients"
        if base_name == "slc/targeted_support_spend":
            layout = _mapping_value(row.get("layout"))
            source_row_id = str(layout.get("source_row_id"))
            return f"slc/{source_row_id}_spend"
        if base_name == "slc/student_loan_repayment":
            return _slc_repayment_target_name(base_name, geography_id, row)
        if base_name == "voa/council_tax":
            return _council_tax_target_name(base_name, geography_id, row)
        if base_name in {"ons/council_tax_band_d", "housing/council_tax_net"}:
            return _local_authority_target_name(base_name, geography_id)
        if base_name == "hmrc/spi_income_band":
            return _spi_income_band_target_name(base_name, row, target_variable)
        if base_name == "ons/tenure":
            return _tenure_target_name(base_name, row)
        if base_name == "ons/household_type":
            return _household_type_target_name(base_name, row)
        if base_name == "ons/demographics":
            return _demographics_target_name(base_name, row)
        if base_name == "dwp/pip_dl_claimants":
            return _pip_dl_target_name(base_name, row)
        if base_name == "dwp/benefit_claimants":
            profile = _dwp_benefit_claimant_profile(row)
            return profile.name if profile is not None else base_name
        if base_name == "dwp/uc_payment_dist":
            return _uc_payment_distribution_target_name(base_name, row)
        if base_name == "dwp/uc/two_child_limit":
            profile = _dwp_two_child_limit_profile(row)
            return profile.name if profile is not None else base_name
        if base_name == "nts/household_vehicle_availability":
            return _nts_vehicle_availability_target_name(base_name, row)
        return base_name
    country_suffixes = {
        "ENG": "england",
        "SCT": "scotland",
        "WLS": "wales",
    }
    suffix = country_suffixes.get(str(geography_id))
    return f"{base_name}_{suffix}" if suffix else base_name


def _target_value_for_arch_fact(
    mapping: UKArchConceptMapping,
    row: Mapping[str, Any],
    target_variable: str,
) -> float:
    value = _numeric_value(row.get("value"))
    if mapping.name == "nts/household_vehicle_availability":
        return value * _NTS_TARGET_HOUSEHOLD_BASE
    if mapping.name == "housing/rent_social":
        return (
            value
            * _EHS_SOCIAL_RENT_WEEKS_PER_YEAR
            * _EHS_SOCIAL_RENT_HOUSEHOLD_BASE
        )
    if mapping.name == "housing/rent_private":
        return (
            value
            * _PRHI_PRIVATE_RENT_MONTHS_PER_YEAR
            * _PRHI_PRIVATE_RENT_HOUSEHOLD_BASE
        )
    if mapping.name == "ons/council_tax_band_d":
        return round(value, 2)
    if (
        mapping.name == "hmrc/spi_income_band"
        and mapping.aggregation is TargetAggregation.SUM
        and target_variable == "property_income"
    ):
        return value * 1.9
    return value


def _target_value_metadata(
    mapping: UKArchConceptMapping,
    row: Mapping[str, Any],
    target_variable: str,
) -> dict[str, object]:
    if mapping.name == "nts/household_vehicle_availability":
        return {
            "source_value": _numeric_value(row.get("value")),
            "source_unit": "share",
            "target_household_base": _NTS_TARGET_HOUSEHOLD_BASE,
            "target_adjustment": "policyengine_nts_share_times_uk_household_base",
            "target_proxy": "england_nts_rate_applied_to_policyengine_uk_household_base",
        }
    if mapping.name == "housing/rent_social":
        return {
            "source_value": _numeric_value(row.get("value")),
            "source_unit": "gbp_per_week",
            "target_weeks_per_year": _EHS_SOCIAL_RENT_WEEKS_PER_YEAR,
            "target_household_base": _EHS_SOCIAL_RENT_HOUSEHOLD_BASE,
            "target_adjustment": "policyengine_ehs_weekly_social_rent_times_52_times_uk_social_renter_base",
            "target_proxy": "england_ehs_social_rent_rate_applied_to_policyengine_uk_social_renter_base",
            "source_period_value": _mapping_value(row.get("period")).get("value"),
        }
    if mapping.name == "housing/rent_private":
        return {
            "source_value": _numeric_value(row.get("value")),
            "source_unit": "gbp_per_month",
            "target_months_per_year": _PRHI_PRIVATE_RENT_MONTHS_PER_YEAR,
            "target_household_base": _PRHI_PRIVATE_RENT_HOUSEHOLD_BASE,
            "target_adjustment": "policyengine_prhi_monthly_private_rent_times_12_times_uk_private_renter_base",
            "target_proxy": "ons_prhi_uk_private_rent_rate_applied_to_policyengine_uk_private_renter_base",
            "source_period_value": _mapping_value(row.get("period")).get("value"),
        }
    if (
        mapping.name == "hmrc/spi_income_band"
        and mapping.aggregation is TargetAggregation.SUM
        and target_variable == "property_income"
    ):
        return {
            "source_value": _numeric_value(row.get("value")),
            "target_adjustment": "policyengine_property_income_scale_1_9",
        }
    if mapping.name == "ons/demographics":
        source = _mapping_value(row.get("source"))
        source_table = str(source.get("source_table") or "")
        if "demographics.csv target profile" in source_table:
            return {
                "target_profile": "policyengine_uk_data_demographics_csv",
                "target_profile_role": "pe_calibration_target_profile",
            }
    if mapping.name == "ons/council_tax_band_d":
        value = _numeric_value(row.get("value"))
        rounded_value = round(value, 2)
        if rounded_value != value:
            return {
                "source_value": value,
                "target_rounding": "round_to_2_decimal_places",
            }
    if _arch_consumer_fact_concept(row) == "uk_demographics.live_birth_count":
        return {"target_proxy": "nrs_live_birth_count_for_babies_under_1"}
    if mapping.name == "dwp/pip_dl_claimants":
        return {
            "target_scope": "dwp_england_wales_abroad_working_age_normal_rules",
        }
    return {}


def _target_period_for_arch_fact(base_name: str, row: Mapping[str, Any]) -> int:
    if base_name in {"housing/rent_private", "housing/rent_social"}:
        return 2025
    if base_name in {"ons/council_tax_band_d", "housing/council_tax_net"}:
        period = _mapping_value(row.get("period"))
        value = period.get("value")
        if period.get("type") == "fiscal_year" and isinstance(value, str):
            return int(value.split("-", maxsplit=1)[0])
    if base_name == "sss/scottish_child_payment":
        period = _mapping_value(row.get("period"))
        value = period.get("value")
        if period.get("type") == "fiscal_year" and isinstance(value, str):
            return int(value.split("-", maxsplit=1)[0])
    return _arch_consumer_fact_period(row)


def _spi_income_band_target_name(
    base_name: str,
    row: Mapping[str, Any],
    target_variable: str,
) -> str:
    bounds = _income_band_bounds(row)
    if bounds is None:
        return base_name
    lower, upper = bounds
    lower_label = f"{lower:_}"
    upper_label = "inf" if upper is None else f"{upper:_}"
    band_label = f"{lower_label}_to_{upper_label}"
    if _arch_consumer_fact_concept(row) in _SPI_RECIPIENT_CONCEPTS:
        return f"hmrc/{target_variable}_count_income_band_{band_label}"
    return f"hmrc/{target_variable}_income_band_{band_label}"


def _income_band_bounds(row: Mapping[str, Any]) -> tuple[int, int | None] | None:
    constraints = _mapping_value(row.get("universe_constraints")).get("constraints") or ()
    lower: int | None = None
    upper: int | None = None
    for constraint in constraints:
        if not isinstance(constraint, Mapping):
            continue
        if constraint.get("variable") != "total_income":
            continue
        operator = constraint.get("operator")
        value = constraint.get("value")
        if not isinstance(value, int):
            continue
        if operator in {">", ">="}:
            lower = value
        elif operator in {"<", "<="}:
            upper = value
    if lower is None:
        return None
    return lower, upper


def _council_tax_target_name(
    base_name: str,
    geography_id: object,
    row: Mapping[str, Any],
) -> str:
    geography_code = _UK_LOCAL_AUTHORITY_GSS_TO_MICROPLEX.get(
        str(geography_id),
    ) or _microplex_geography_code("region", geography_id)
    if not geography_code:
        return base_name
    layout = _mapping_value(row.get("layout"))
    measure_id = str(layout.get("measure_id") or "")
    if measure_id == "total":
        suffix = "total"
    elif measure_id.startswith("band_") and len(measure_id) == len("band_a"):
        suffix = measure_id.removeprefix("band_").upper()
    else:
        return base_name
    return f"{base_name}/{geography_code}/{suffix}"


def _local_authority_target_name(base_name: str, geography_id: object) -> str:
    geography_code = _microplex_geography_code("local_authority", geography_id)
    if not geography_code:
        return base_name
    return f"{base_name}/{geography_code}"


def _tenure_target_name(base_name: str, row: Mapping[str, Any]) -> str:
    layout = _mapping_value(row.get("layout"))
    measure_id = str(layout.get("measure_id") or "")
    suffixes = {
        "owned_outright": "tenure_england_owned_outright",
        "owned_with_mortgage": "tenure_england_owned_with_mortgage",
        "private_rent": "tenure_england_rented_privately",
        "social_rent": "tenure_england_social_rent",
        "total": "tenure_england_total",
    }
    suffix = suffixes.get(measure_id)
    return f"ons/{suffix}" if suffix else base_name


def _household_type_target_name(base_name: str, row: Mapping[str, Any]) -> str:
    layout = _mapping_value(row.get("layout"))
    return _HOUSEHOLD_TYPE_TARGET_NAMES.get(
        str(layout.get("source_row_id")),
        base_name,
    )


def _demographics_target_name(base_name: str, row: Mapping[str, Any]) -> str:
    layout = _mapping_value(row.get("layout"))
    source = _mapping_value(row.get("source"))
    source_row_id = str(layout.get("source_row_id") or "")
    measure_id = str(layout.get("measure_id") or "")
    if source_row_id == "all":
        return "ons/uk_population"
    if source_row_id.startswith(("female_", "male_")):
        return f"ons/{source_row_id}"
    source_table = str(source.get("source_table") or "")
    if "demographics.csv target profile" in source_table and source_row_id:
        return f"ons/{source_row_id}"
    if measure_id == "children_under_16_count":
        return "ons/scotland_children_under_16"
    if measure_id == "live_birth_count":
        return "ons/scotland_babies_under_1"
    return base_name


def _pip_dl_target_name(base_name: str, row: Mapping[str, Any]) -> str:
    layout = _mapping_value(row.get("layout"))
    suffixes = {
        "standard": "dwp/pip_dl_standard_claimants",
        "enhanced": "dwp/pip_dl_enhanced_claimants",
    }
    return suffixes.get(str(layout.get("source_row_id")), base_name)


def _uc_payment_distribution_target_name(
    base_name: str,
    row: Mapping[str, Any],
) -> str:
    family_type = _uc_family_type(row)
    if family_type is None:
        return base_name

    bounds = _uc_payment_annual_bounds(row)
    if bounds is None:
        return base_name
    lower, upper = bounds
    if upper is None:
        return f"{base_name}/{family_type}_annual_payment_nan_to_nan"
    return (
        f"{base_name}/{family_type}_annual_payment_"
        f"{lower:_.0f}_to_{upper:_.0f}"
    )


def _uc_family_type(row: Mapping[str, Any]) -> str | None:
    layout = _mapping_value(row.get("layout"))
    measure_family_type = _UC_FAMILY_TYPE_VALUES.get(str(layout.get("measure_id")))
    if measure_family_type is not None:
        return measure_family_type

    constraints = _mapping_value(row.get("universe_constraints")).get("constraints") or ()
    for constraint in constraints:
        if not isinstance(constraint, Mapping):
            continue
        if (
            constraint.get("variable") == "uk_universal_credit.family_type"
            and constraint.get("operator") == "=="
        ):
            return _UC_FAMILY_TYPE_VALUES.get(str(constraint.get("value")))
    return None


def _uc_payment_annual_bounds(row: Mapping[str, Any]) -> tuple[float, float | None] | None:
    constraints = _mapping_value(row.get("universe_constraints")).get("constraints") or ()
    lower: float | None = None
    upper: float | None = None
    for constraint in constraints:
        if not isinstance(constraint, Mapping):
            continue
        if constraint.get("variable") != "uk_universal_credit.monthly_award_amount":
            continue
        value = constraint.get("value")
        if not isinstance(value, int | float):
            continue
        operator = constraint.get("operator")
        if operator == ">":
            lower = (float(value) + 0.01) * 12
        elif operator == ">=":
            lower = float(value) * 12
        elif operator in {"<", "<="}:
            upper = float(value) * 12
    if lower is None:
        return None
    return lower, upper


def _nts_vehicle_availability_target_name(
    base_name: str,
    row: Mapping[str, Any],
) -> str:
    layout = _mapping_value(row.get("layout"))
    suffixes = {
        "no_car_or_van": "nts/households_no_vehicle",
        "one_car_or_van": "nts/households_one_vehicle",
        "two_or_more_cars_or_vans": "nts/households_two_plus_vehicles",
    }
    return suffixes.get(str(layout.get("source_row_id")), base_name)


def _student_loan_plan_value(plan: str) -> str:
    return _STUDENT_LOAN_PLAN_VALUES.get(plan, plan)


def _slc_repayment_target_name(
    base_name: str,
    geography_id: object,
    row: Mapping[str, Any],
) -> str:
    layout = _mapping_value(row.get("layout"))
    measure_id = str(layout.get("measure_id"))
    country_slug = _UK_COUNTRY_TO_TARGET_SLUG.get(str(geography_id))
    if measure_id == "total_higher_education" and country_slug:
        return f"{base_name}/{country_slug}"
    if str(geography_id) == "E92000001" and measure_id == "plan_1":
        return f"{base_name}/england/plan_1"
    return f"{base_name}/{measure_id}"


def _is_slc_repayment_rollup_component(row: Mapping[str, Any]) -> bool:
    if _arch_consumer_fact_concept(row) != "uk_student_loans.net_repayments_posted":
        return False
    layout = _mapping_value(row.get("layout"))
    return str(layout.get("measure_id")) in _SLC_REPAYMENT_ROLLUP_COMPONENTS


def _is_benefit_cap_total_reduction_rollup_component(
    row: Mapping[str, Any],
) -> bool:
    if _arch_consumer_fact_concept(row) != "uk_benefit_cap.capped_universal_credit_households":
        return False
    layout = _mapping_value(row.get("layout"))
    measure_id = str(layout.get("measure_id"))
    return measure_id not in {"", "None", "total"}


def _benefit_cap_monthly_reduction_midpoint(row: Mapping[str, Any]) -> float:
    constraints = _mapping_value(row.get("universe_constraints")).get("constraints") or ()
    lower: float | None = None
    upper: float | None = None
    for constraint in constraints:
        if not isinstance(constraint, Mapping):
            continue
        if constraint.get("variable") != "uk_benefit_cap.monthly_reduction_amount":
            continue
        value = constraint.get("value")
        if not isinstance(value, int | float):
            continue
        operator = constraint.get("operator")
        if operator in {">", ">="}:
            lower = float(value) + (0.01 if operator == ">" else 0.0)
        elif operator in {"<", "<="}:
            upper = float(value) - (0.01 if operator == "<" else 0.0)
    if lower is None and upper is None:
        raise ValueError("Benefit cap band row has no monthly reduction bounds")
    if lower is None:
        lower = 0.01
    if upper is None:
        upper = lower + 100
    return (lower + upper) / 2


def _round_to_nearest(value: float, base: int) -> float:
    return float(int(round(value / base) * base))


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
