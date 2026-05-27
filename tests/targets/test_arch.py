from __future__ import annotations

import json
from pathlib import Path

import pytest
from microplex.core import EntityType
from microplex.targets import FilterOperator, TargetAggregation, TargetQuery

from microplex_uk.targets import ArchConsumerFactJSONLUKTargetProvider


def _consumer_fact(
    *,
    concept: str,
    value: float,
    geography_id: str = "GBR",
    geography_level: str = "country",
    geography_name: str | None = None,
    source_concept: str | None = None,
) -> dict:
    return {
        "schema_version": "arch.consumer_fact.v1",
        "concept_alignment": {
            "canonical_concept": concept,
            "source_concept": source_concept or concept,
            "relation": "source_label",
            "authority": "arch-uk",
        },
        "observed_measure": {
            "source_name": "obr",
            "source_table": "OBR detailed forecast tables",
            "unit": "gbp",
        },
        "period": {"type": "fiscal_year", "value": 2025},
        "geography": {
            "id": geography_id,
            "level": geography_level,
            "name": geography_name or geography_id,
        },
        "lineage": {
            "source_record_id": f"{concept}.all.amount",
            "source_cell_keys": ["cell-1"],
            "source_row_keys": ["row-1"],
        },
        "source": {
            "source_name": "obr",
            "source_table": "OBR detailed forecast tables",
            "url": "https://obr.uk/",
            "vintage": "march_2026",
        },
        "value": value,
    }


def _salary_sacrifice_count_fact(*, source_row_id: str, value: float) -> dict:
    constraints = [
        {
            "variable": "salary_sacrifice.uses_pension_salary_sacrifice",
            "operator": "==",
            "value": True,
        }
    ]
    if source_row_id == "above_2000":
        constraints.append(
            {
                "variable": "salary_sacrifice.annual_pension_contribution",
                "operator": ">",
                "value": 2000,
            }
        )
    elif source_row_id == "at_or_below_2000":
        constraints.append(
            {
                "variable": "salary_sacrifice.annual_pension_contribution",
                "operator": "<=",
                "value": 2000,
            }
        )
    row = _consumer_fact(
        concept="uk_pensions.pension_salary_sacrifice_employee_count",
        value=value,
        source_concept="hmrc.salary_sacrifice_reform.pension_salary_sacrifice_employee_count",
    )
    row["aggregation"] = {"method": "count"}
    row["entity"] = {"name": "person", "role": "employee"}
    row["layout"] = {"source_row_id": source_row_id}
    row["observed_measure"]["unit"] = "persons"
    row["source"]["source_name"] = "hmrc"
    row["observed_measure"]["source_name"] = "hmrc"
    row["universe_constraints"] = {
        "domain": "uk_pensions",
        "constraints": constraints,
    }
    return row


def _salary_sacrifice_relief_fact(
    *,
    concept: str,
    source_row_id: str,
    value: float,
) -> dict:
    row = _consumer_fact(
        concept=concept,
        value=value,
        source_concept="hmrc.value_of_relief",
    )
    row["period"] = {"type": "tax_year", "value": "2023-24"}
    row["layout"] = {"source_row_id": source_row_id}
    row["source"]["source_name"] = "hmrc"
    row["observed_measure"]["source_name"] = "hmrc"
    row["observed_measure"]["source_table"] = (
        "HMRC personal pensions pension tax relief Tables 6.1 and 6.2"
    )
    row["source"]["source_table"] = (
        "HMRC personal pensions pension tax relief Tables 6.1 and 6.2"
    )
    return row


def _private_school_pupil_fact(*, value: float) -> dict:
    row = _consumer_fact(
        concept="isc.independent_school_pupil_count",
        value=value,
        source_concept="isc.census_2024.isc_member_school_pupils",
    )
    row["aggregation"] = {"method": "count"}
    row["entity"] = {"name": "person", "role": "independent_school_pupil"}
    row["period"] = {"type": "calendar_year", "value": 2024}
    row["observed_measure"]["unit"] = "persons"
    row["source"]["source_name"] = "isc"
    row["observed_measure"]["source_name"] = "isc"
    row["layout"] = {
        "source_row_id": "isc_member_school_pupils",
        "measure_id": "pupil_count",
    }
    row["universe_constraints"] = {
        "domain": "education",
        "constraints": [
            {
                "variable": "school.sector",
                "operator": "==",
                "value": "independent",
            },
            {
                "variable": "school.membership",
                "operator": "==",
                "value": "isc_member",
            },
        ],
    }
    return row


def _slc_borrower_fact(
    *,
    concept: str,
    plan: str,
    borrower_status: str,
    value: float,
) -> dict:
    row = _consumer_fact(
        concept=concept,
        value=value,
        geography_id="E92000001",
        source_concept=f"slc.{concept.rsplit('.', maxsplit=1)[-1]}",
    )
    row["aggregation"] = {"method": "count"}
    row["entity"] = {"name": "person", "role": "student_loan_borrower"}
    row["observed_measure"]["unit"] = "count"
    row["source"]["source_name"] = "slc"
    row["observed_measure"]["source_name"] = "slc"
    row["layout"] = {
        "source_row_id": plan,
        "measure_id": "borrower_count",
        "record_set_id": f"slc_student_loan_forecasts.cy2025.{borrower_status}",
    }
    row["universe_constraints"] = {
        "domain": "uk_student_loans",
        "constraints": [
            {
                "variable": "uk_student_loans.borrower_status",
                "operator": "==",
                "value": borrower_status,
            },
            {
                "variable": "uk_student_loans.repayment_plan",
                "operator": "==",
                "value": plan,
            },
        ],
    }
    return row


def _slc_student_support_fact(
    *,
    concept: str,
    source_row_id: str,
    measure_id: str,
    value: float,
    unit: str = "gbp",
) -> dict:
    row = _consumer_fact(
        concept=concept,
        value=value,
        geography_id="E92000001",
        source_concept=f"slc.{concept.rsplit('.', maxsplit=1)[-1]}",
    )
    row["entity"] = {"name": "person", "role": "full_time_applicant"}
    row["observed_measure"]["unit"] = unit
    row["source"]["source_name"] = "slc"
    row["observed_measure"]["source_name"] = "slc"
    row["layout"] = {
        "source_row_id": source_row_id,
        "measure_id": measure_id,
        "record_set_id": f"slc_student_support.cy2025.{measure_id}",
    }
    if source_row_id != "all":
        row["universe_constraints"] = {
            "domain": "uk_student_support",
            "constraints": [
                {
                    "variable": "uk_student_support.product",
                    "operator": "==",
                    "value": source_row_id,
                }
            ],
        }
    return row


def _slc_repayment_fact(
    *,
    measure_id: str,
    value: float,
    geography_id: str = "E92000001",
    repayment_plan: str | None = None,
    course_mode: str | None = None,
) -> dict:
    row = _consumer_fact(
        concept="uk_student_loans.net_repayments_posted",
        value=value,
        geography_id=geography_id,
        source_concept="slc.net_repayments_posted_during_financial_year_by_repayment_plan",
    )
    row["period"] = {"type": "fiscal_year", "value": "2024-25"}
    row["entity"] = {"name": "person", "role": "student_loan_borrower"}
    row["observed_measure"]["unit"] = "gbp"
    row["source"]["source_name"] = "slc"
    row["observed_measure"]["source_name"] = "slc"
    row["layout"] = {
        "source_row_id": "all",
        "measure_id": measure_id,
        "record_set_id": "slc_student_loans.fy2024_25.repayments",
    }
    constraints = []
    if course_mode is not None:
        constraints.append(
            {
                "variable": "uk_student_loans.course_mode",
                "operator": "==",
                "value": course_mode,
            }
        )
    if repayment_plan is not None:
        constraints.append(
            {
                "variable": "uk_student_loans.repayment_plan",
                "operator": "==",
                "value": repayment_plan,
            }
        )
    row["universe_constraints"] = {"domain": "uk_student_loans"}
    if constraints:
        row["universe_constraints"]["constraints"] = constraints
    row["lineage"]["source_record_id"] = f"slc.repayments.{measure_id}"
    row["lineage"]["source_cell_keys"] = [f"cell-{measure_id}"]
    return row


def _ons_savings_interest_fact(*, value: float) -> dict:
    row = _consumer_fact(
        concept="uk_personal_income.savings_interest_income",
        value=value,
        source_concept="ons.haxv_households_s14_interest_resources",
    )
    row["period"] = {"type": "calendar_year", "value": 2025}
    row["entity"] = {"name": "household", "role": "ons_s14_households_sector"}
    row["source"]["source_name"] = "ons"
    row["observed_measure"]["source_name"] = "ons"
    row["layout"] = {"source_row_id": "haxv", "measure_id": "amount"}
    return row


def _scottish_child_payment_fact(*, value: float) -> dict:
    row = _consumer_fact(
        concept="uk_public_sector.scottish_child_payment_expenditure",
        value=value,
        geography_id="S92000003",
        geography_level="region",
        source_concept="scottish_government.scottish_child_payment_spend",
    )
    row["period"] = {"type": "fiscal_year", "value": "2025-26"}
    row["source"]["source_name"] = "scottish_government"
    row["observed_measure"]["source_name"] = "scottish_government"
    row["layout"] = {
        "source_row_id": "scottish_child_payment",
        "measure_id": "spend",
    }
    row["universe_constraints"] = {
        "domain": "uk_social_security",
        "constraints": [
            {
                "variable": "uk_social_security.benefit",
                "operator": "==",
                "value": "scottish_child_payment",
            }
        ],
    }
    return row


def _council_tax_band_fact(
    *,
    geography_id: str,
    measure_id: str,
    value: float,
    geography_level: str = "region",
    geography_name: str | None = None,
    source_name: str = "voa",
) -> dict:
    region = {
        "E12000007": "LONDON",
        "S92000003": "SCOTLAND",
    }.get(geography_id)
    row = _consumer_fact(
        concept="uk_housing.council_tax_chargeable_dwellings",
        value=value,
        geography_id=geography_id,
        geography_level=geography_level,
        geography_name=geography_name,
        source_concept=f"{source_name}.council_tax_band_chargeable_properties",
    )
    row["period"] = {"type": "calendar_year", "value": 2025}
    row["aggregation"] = {"method": "count"}
    row["entity"] = {"name": "dwelling", "role": "chargeable_council_tax_dwelling"}
    row["observed_measure"]["unit"] = "count"
    row["source"]["source_name"] = source_name
    row["observed_measure"]["source_name"] = source_name
    row["layout"] = {
        "source_row_id": (region or geography_id).lower(),
        "measure_id": measure_id,
    }
    constraints = []
    if region is not None:
        constraints.append(
            {
                "variable": "uk_region",
                "operator": "==",
                "value": region,
            }
        )
    if measure_id.startswith("band_"):
        constraints.insert(
            0,
            {
                "variable": "council_tax_band",
                "operator": "==",
                "value": measure_id.removeprefix("band_").upper(),
            },
        )
    row["universe_constraints"] = {
        "domain": "uk_council_tax_chargeable_dwellings",
        "constraints": constraints,
    }
    return row


def _council_tax_band_d_fact(
    *,
    geography_id: str = "E06000001",
    geography_name: str = "Hartlepool",
    value: float = 2_560.2,
    source_name: str = "mhclg",
) -> dict:
    row = _consumer_fact(
        concept="uk_housing.average_band_d_council_tax",
        value=value,
        geography_id=geography_id,
        geography_level="local_authority",
        geography_name=geography_name,
        source_concept=(
            f"{source_name}.average_band_d_council_tax_including_local_and_major_precepts"
        ),
    )
    row["period"] = {"type": "fiscal_year", "value": "2026-27"}
    row["aggregation"] = {"method": "mean"}
    row["entity"] = {"name": "household", "role": "council_tax_payer"}
    row["observed_measure"]["unit"] = "gbp"
    row["source"]["source_name"] = source_name
    row["observed_measure"]["source_name"] = source_name
    row["source"]["source_table"] = (
        "Council Tax levels set by local authorities in England 2026 to 2027 "
        "Table 10 Local Authority Level Data"
    )
    row["observed_measure"]["source_table"] = row["source"]["source_table"]
    row["source"]["url"] = (
        "https://www.gov.uk/government/statistics/council-tax-levels-set-by-"
        "local-authorities-in-england-2026-to-2027"
    )
    row["lineage"] = {
        "source_record_id": (
            "mhclg_council_tax_levels.fy2026_27.local_authority_band_d."
            f"{geography_id.lower()}.average_band_d"
        ),
        "source_cell_keys": ["band-d-cell"],
        "source_row_keys": ["band-d-row"],
    }
    row["layout"] = {
        "source_row_id": geography_id.lower(),
        "measure_id": "average_band_d",
    }
    return row


def _council_tax_income_fact(
    *,
    geography_id: str = "W06000001",
    geography_name: str = "Isle of Anglesey",
    value: float = 63_114_620,
    source_name: str = "stats_wales",
) -> dict:
    row = _consumer_fact(
        concept="uk_public_sector.council_tax_income",
        value=value,
        geography_id=geography_id,
        geography_level="local_authority",
        geography_name=geography_name,
        source_concept=f"{source_name}.council_tax_income",
    )
    row["period"] = {"type": "fiscal_year", "value": "2026-27"}
    row["aggregation"] = {"method": "sum"}
    row["entity"] = {"name": "household", "role": "council_tax_payer"}
    row["observed_measure"]["unit"] = "gbp"
    row["source"]["source_name"] = source_name
    row["observed_measure"]["source_name"] = source_name
    row["layout"] = {
        "source_row_id": geography_id.lower(),
        "measure_id": "council_tax_income",
    }
    return row


def _council_tax_taxbase_fact(
    *,
    geography_id: str = "E06000001",
    geography_name: str = "Hartlepool",
    value: float = 69_069.6,
) -> dict:
    row = _consumer_fact(
        concept="uk_housing.council_taxbase_after_council_tax_support",
        value=value,
        geography_id=geography_id,
        geography_level="local_authority",
        geography_name=geography_name,
        source_concept="mhclg.tax_base_after_allowance_for_council_tax_support",
    )
    row["period"] = {"type": "calendar_year", "value": 2025}
    row["aggregation"] = {"method": "sum"}
    row["entity"] = {"name": "dwelling", "role": "band_d_equivalent_dwelling"}
    row["observed_measure"]["unit"] = "band_d_equivalent_dwellings"
    row["source"]["source_name"] = "mhclg"
    row["observed_measure"]["source_name"] = "mhclg"
    row["source"]["source_table"] = (
        "Council Taxbase: Local authority level data for 2025 (revised)"
    )
    row["observed_measure"]["source_table"] = row["source"]["source_table"]
    row["source"]["url"] = (
        "https://www.gov.uk/government/statistics/council-taxbase-2025-in-"
        "england"
    )
    row["lineage"] = {
        "source_record_id": (
            "mhclg_council_taxbase.cy2025.local_authority_taxbase_after_"
            f"support.{geography_id.lower()}.taxbase_after_council_tax_support"
        ),
        "source_cell_keys": ["taxbase-cell"],
        "source_row_keys": ["taxbase-row"],
    }
    row["layout"] = {
        "source_row_id": geography_id.lower(),
        "measure_id": "taxbase_after_council_tax_support",
    }
    return row


def _hmrc_spi_income_band_fact(
    *,
    concept: str,
    measure_id: str,
    value: float,
    lower: int = 12_570,
    upper: int | None = 15_000,
) -> dict:
    row = _consumer_fact(
        concept=concept,
        value=value,
        source_concept=f"hmrc_spi.{measure_id}",
    )
    row["period"] = {"type": "tax_year", "value": "2022-23"}
    row["entity"] = {"name": "person", "role": "taxpayer"}
    row["source"]["source_name"] = "hmrc_spi"
    row["observed_measure"]["source_name"] = "hmrc_spi"
    row["observed_measure"]["unit"] = (
        "count" if measure_id.endswith("_count") else "gbp"
    )
    row["aggregation"] = {
        "method": "count" if measure_id.endswith("_count") else "sum"
    }
    row["layout"] = {
        "source_row_id": "income_band",
        "measure_id": measure_id,
    }
    constraints = [
        {
            "variable": "total_income",
            "operator": "<",
            "value": upper,
        },
        {
            "variable": "total_income",
            "operator": ">=",
            "value": lower,
        },
    ]
    if upper is None:
        constraints = constraints[1:]
    row["universe_constraints"] = {
        "domain": "uk_taxpayers_with_income_tax_liability",
        "constraints": constraints,
    }
    return row


def _ons_tenure_fact(*, measure_id: str, value: float) -> dict:
    row = _consumer_fact(
        concept="uk_housing.dwelling_count",
        value=value,
        geography_id="E92000001",
        source_concept=f"ons.spree_{measure_id}_dwelling_stock",
    )
    row["period"] = {"type": "calendar_year", "value": 2024}
    row["entity"] = {"name": "dwelling", "role": "dwelling_stock"}
    row["observed_measure"]["unit"] = "count"
    row["source"]["source_name"] = "ons"
    row["observed_measure"]["source_name"] = "ons"
    row["aggregation"] = {"method": "count"}
    row["layout"] = {
        "source_row_id": "england",
        "measure_id": measure_id,
    }
    tenure_values = {
        "owned_outright": "OWNED_OUTRIGHT",
        "owned_with_mortgage": "OWNED_WITH_MORTGAGE",
        "private_rent": "RENT_PRIVATELY",
        "social_rent": "SOCIAL_RENT",
    }
    row["universe_constraints"] = {"domain": "uk_housing"}
    if measure_id in tenure_values:
        row["universe_constraints"]["constraints"] = [
            {
                "variable": "tenure_type",
                "operator": "==",
                "value": tenure_values[measure_id],
            }
        ]
    return row


def _ons_household_type_fact(*, source_row_id: str, value: float) -> dict:
    row = _consumer_fact(
        concept="uk_households.household_count",
        value=value,
        geography_id="GBR",
        source_concept="ons.families_households_table_7_households_by_type",
    )
    row["period"] = {"type": "calendar_year", "value": 2024}
    row["entity"] = {"name": "household", "role": "household"}
    row["observed_measure"]["unit"] = "count"
    row["source"]["source_name"] = "ons"
    row["observed_measure"]["source_name"] = "ons"
    row["source"]["source_table"] = "ONS Families and households 2024 Table 7"
    row["observed_measure"]["source_table"] = (
        "ONS Families and households 2024 Table 7"
    )
    row["aggregation"] = {"method": "count"}
    row["layout"] = {
        "source_row_id": source_row_id,
        "measure_id": "households",
        "record_set_id": "ons_families_households.cy2024.households_by_type",
    }
    row["universe_constraints"] = {
        "domain": "uk_households",
        "constraints": [
            {
                "variable": "uk_households.household_type",
                "operator": "==",
                "value": source_row_id,
            }
        ],
    }
    row["lineage"]["source_record_id"] = (
        f"ons_families_households.cy2024.households_by_type."
        f"{source_row_id}.households"
    )
    row["lineage"]["source_cell_keys"] = [f"cell-{source_row_id}"]
    return row


def _ehs_social_rent_fact(*, value: float = 118) -> dict:
    row = _consumer_fact(
        concept="uk_housing.mean_weekly_social_rent",
        value=value,
        geography_id="E92000001",
        source_concept="mhclg_ehs.mean_weekly_social_rent",
    )
    row["period"] = {"type": "fiscal_year", "value": "2023-24"}
    row["entity"] = {"name": "dwelling", "role": "social_rented_dwelling"}
    row["observed_measure"]["unit"] = "gbp_per_week"
    row["source"]["source_name"] = "mhclg"
    row["observed_measure"]["source_name"] = "mhclg"
    row["source"]["source_table"] = "English Housing Survey 2023-24 rented sectors"
    row["observed_measure"]["source_table"] = (
        "English Housing Survey 2023-24 rented sectors"
    )
    row["aggregation"] = {"method": "mean"}
    row["layout"] = {
        "source_row_id": "social_rent",
        "measure_id": "mean_weekly_rent",
        "record_set_id": "mhclg_ehs.fy2023_24.social_rent_weekly_costs",
    }
    row["universe_constraints"] = {
        "domain": "uk_housing",
        "constraints": [
            {
                "variable": "housing.tenure",
                "operator": "==",
                "value": "social_rent",
            }
        ],
    }
    row["lineage"]["source_record_id"] = (
        "mhclg_ehs.fy2023_24.social_rent_weekly_costs.social_rent.mean_weekly_rent"
    )
    row["lineage"]["source_cell_keys"] = ["cell-mean-weekly-rent"]
    return row


def _ons_private_rent_fact(*, value: float = 1_374) -> dict:
    row = _consumer_fact(
        concept="uk_housing.average_monthly_private_rent",
        value=value,
        geography_id="GBR",
        source_concept="ons_prhi.average_monthly_private_rent",
    )
    row["period"] = {"type": "month", "value": "2026-02"}
    row["entity"] = {"name": "dwelling", "role": "private_rented_dwelling"}
    row["observed_measure"]["unit"] = "gbp_per_month"
    row["source"]["source_name"] = "ons"
    row["observed_measure"]["source_name"] = "ons"
    row["source"]["source_table"] = "Private rent and house prices UK March 2026"
    row["observed_measure"]["source_table"] = (
        "Private rent and house prices UK March 2026"
    )
    row["aggregation"] = {"method": "mean"}
    row["layout"] = {
        "source_row_id": "private_rent",
        "measure_id": "average_monthly_rent",
        "record_set_id": "ons_prhi.month2026_02.uk_private_rent",
    }
    row["universe_constraints"] = {
        "domain": "uk_housing",
        "constraints": [
            {
                "variable": "housing.tenure",
                "operator": "==",
                "value": "private_rent",
            }
        ],
    }
    row["lineage"]["source_record_id"] = (
        "ons_prhi.month2026_02.uk_private_rent.private_rent.average_monthly_rent"
    )
    row["lineage"]["source_cell_keys"] = ["cell-average-monthly-rent"]
    return row


def _ons_land_value_fact(*, source_row_id: str, value: float) -> dict:
    row = _consumer_fact(
        concept="uk_wealth.land_value",
        value=value,
        geography_id="GBR",
        source_concept="ons.national_balance_sheet_an211_land",
    )
    row["period"] = {"type": "calendar_year", "value": 2024}
    row["entity"] = {"name": "institutional_sector", "role": "national_accounts_sector"}
    row["observed_measure"]["unit"] = "gbp"
    row["source"]["source_name"] = "ons"
    row["observed_measure"]["source_name"] = "ons"
    row["source"]["source_table"] = "ONS National Balance Sheet 2025 reference tables"
    row["observed_measure"]["source_table"] = (
        "ONS National Balance Sheet 2025 reference tables"
    )
    row["source"]["vintage"] = "national_balance_sheet_2025"
    row["aggregation"] = {"method": "sum"}
    row["layout"] = {
        "source_row_id": source_row_id,
        "measure_id": "land_value",
        "record_set_id": f"ons_nbs.cy2024.{source_row_id}_land",
    }
    row["universe_constraints"] = {
        "domain": "uk_wealth",
        "constraints": [
            {
                "variable": "national_accounts.institutional_sector",
                "operator": "==",
                "value": source_row_id,
            }
        ],
    }
    row["lineage"]["source_record_id"] = (
        f"ons_nbs.cy2024.{source_row_id}_land.{source_row_id}.land_value"
    )
    row["lineage"]["source_cell_keys"] = [f"cell-{source_row_id}"]
    return row


def _ons_regional_land_profile_fact(
    *,
    region: str,
    measure_id: str,
    value: float,
) -> dict:
    concept_by_measure = {
        "avg_house_price": "uk_land_profile.average_house_price",
        "dwellings": "uk_land_profile.dwelling_count",
    }
    row = _consumer_fact(
        concept=concept_by_measure[measure_id],
        value=value,
        geography_id="GBR",
        source_concept=f"policyengine_uk_data.regional_land_values.{measure_id}",
    )
    row["period"] = {"type": "calendar_year", "value": 2025}
    row["entity"] = {"name": "dwelling", "role": "regional_land_value_split_profile"}
    row["observed_measure"]["unit"] = (
        "gbp" if measure_id == "avg_house_price" else "count"
    )
    row["source"]["source_name"] = "ons"
    row["observed_measure"]["source_name"] = "ons"
    row["source"]["source_table"] = (
        "PolicyEngine UK regional_land_values.csv profile used to split ONS "
        "household land value"
    )
    row["observed_measure"]["source_table"] = row["source"]["source_table"]
    row["source"]["vintage"] = "policyengine_uk_data_regional_land_profile"
    row["aggregation"] = {
        "method": "mean" if measure_id == "avg_house_price" else "count"
    }
    row["layout"] = {
        "source_row_id": region,
        "measure_id": measure_id,
        "record_set_id": "ons.cy2025.policyengine_uk_regional_land_profile",
    }
    row["universe_constraints"] = {
        "domain": "uk_household_land_value_regional_split_profile",
        "constraints": [
            {
                "variable": "region",
                "operator": "==",
                "value": region,
            }
        ],
    }
    row["lineage"]["source_record_id"] = (
        f"ons.cy2025.policyengine_uk_regional_land_profile.{region}.{measure_id}"
    )
    row["lineage"]["source_cell_keys"] = [f"cell-{region}-{measure_id}"]
    row["lineage"]["source_row_keys"] = [f"row-{region}"]
    return row


def _ons_population_projection_fact(
    *,
    source_row_id: str,
    value: float,
    constraints: list[dict] | None = None,
) -> dict:
    row = _consumer_fact(
        concept="uk_demographics.population",
        value=value,
        source_concept="ons.principal_population_projection_population",
    )
    row["period"] = {"type": "calendar_year", "value": 2025}
    row["entity"] = {
        "name": "person",
        "role": "projected_usual_resident_population",
    }
    row["observed_measure"]["unit"] = "count"
    row["source"]["source_name"] = "ons"
    row["observed_measure"]["source_name"] = "ons"
    row["aggregation"] = {"method": "count"}
    row["layout"] = {
        "source_row_id": source_row_id,
        "measure_id": "population_count",
    }
    row["universe_constraints"] = {"domain": "uk_demographics"}
    if constraints:
        row["universe_constraints"]["constraints"] = constraints
    return row


def _nrs_under_16_fact(*, value: float) -> dict:
    row = _consumer_fact(
        concept="uk_demographics.population_count",
        value=value,
        geography_id="S92000003",
        source_concept="nrs.mid_year_population_under_16",
    )
    row["period"] = {"type": "calendar_year", "value": 2024}
    row["entity"] = {"name": "person", "role": "usual_resident_population"}
    row["observed_measure"]["unit"] = "count"
    row["source"]["source_name"] = "nrs"
    row["observed_measure"]["source_name"] = "nrs"
    row["aggregation"] = {"method": "count"}
    row["layout"] = {
        "source_row_id": "scotland",
        "measure_id": "children_under_16_count",
    }
    row["universe_constraints"] = {
        "domain": "uk_demographics",
        "constraints": [
            {
                "variable": "person.age",
                "operator": "<",
                "value": 16,
            },
            {
                "variable": "person.age",
                "operator": ">=",
                "value": 0,
            },
        ],
    }
    return row


def _nrs_live_birth_fact(*, value: float) -> dict:
    row = _consumer_fact(
        concept="uk_demographics.live_birth_count",
        value=value,
        geography_id="S92000003",
        source_concept="nrs.vital_events_live_births",
    )
    row["period"] = {"type": "calendar_year", "value": 2024}
    row["entity"] = {"name": "person", "role": "live_birth"}
    row["observed_measure"]["unit"] = "count"
    row["source"]["source_name"] = "nrs"
    row["observed_measure"]["source_name"] = "nrs"
    row["aggregation"] = {"method": "count"}
    row["layout"] = {
        "source_row_id": "scotland",
        "measure_id": "live_birth_count",
    }
    row["universe_constraints"] = {"domain": "uk_demographics"}
    return row


def _dwp_pip_daily_living_fact(*, award_status: str, value: float) -> dict:
    row = _consumer_fact(
        concept="uk_personal_independence_payment.daily_living_component_claimants",
        value=value,
        geography_id="DWP_EW_ABROAD",
        geography_level="statistical_scope",
        source_concept="dwp_foi.pip_daily_living_component_claimants_by_award_rate",
    )
    row["period"] = {"type": "month", "value": "2025-01"}
    row["entity"] = {"name": "person", "role": "pip_claimant"}
    row["aggregation"] = {"method": "count"}
    row["observed_measure"]["unit"] = "count"
    row["source"]["source_name"] = "dwp"
    row["observed_measure"]["source_name"] = "dwp"
    row["layout"] = {
        "source_row_id": award_status,
        "measure_id": "claimants",
    }
    row["universe_constraints"] = {
        "domain": "uk_personal_independence_payment",
        "constraints": [
            {
                "variable": "uk_personal_independence_payment.component",
                "operator": "==",
                "value": "daily_living",
            },
            {
                "variable": (
                    "uk_personal_independence_payment.daily_living_award_status"
                ),
                "operator": "==",
                "value": award_status,
            },
            {
                "variable": "uk_personal_independence_payment.rules",
                "operator": "==",
                "value": "normal_rules",
            },
        ],
    }
    return row


def _dwp_benefit_claimants_fact(
    *,
    source_concept: str,
    source_row_id: str,
    value: float,
) -> dict:
    row = _consumer_fact(
        concept="uk_social_security.benefit_claimants",
        value=value,
        source_concept=source_concept,
    )
    row["period"] = {"type": "month", "value": "2025-08"}
    row["entity"] = {"name": "person", "role": "benefit_claimant"}
    row["aggregation"] = {"method": "count"}
    row["observed_measure"]["unit"] = "count"
    row["source"]["source_name"] = "dwp"
    row["observed_measure"]["source_name"] = "dwp"
    row["layout"] = {
        "source_row_id": source_row_id,
        "measure_id": "claimants",
    }
    constraints = []
    if source_concept == "dwp.benefit_claimants_by_benefit_type":
        constraints.append(
            {
                "variable": "uk_social_security.benefit",
                "operator": "==",
                "value": source_row_id,
            }
        )
    else:
        constraints.extend(
            [
                {
                    "variable": "uk_social_security.benefit",
                    "operator": "==",
                    "value": "employment_and_support_allowance",
                },
                {
                    "variable": "uk_social_security.esa_claim_type",
                    "operator": "==",
                    "value": source_row_id,
                },
            ]
        )
    row["universe_constraints"] = {
        "domain": "uk_social_security",
        "constraints": constraints,
    }
    return row


def _dwp_benefit_cap_fact(
    *,
    measure_id: str,
    value: float,
    constraints: list[dict] | None = None,
) -> dict:
    source_concept = (
        "dwp.benefit_cap_point_in_time_uc_capped_households"
        if measure_id == "total"
        else "dwp.benefit_cap_point_in_time_uc_capped_households_by_monthly_amount_capped"
    )
    row = _consumer_fact(
        concept="uk_benefit_cap.capped_universal_credit_households",
        value=value,
        source_concept=source_concept,
    )
    row["period"] = {"type": "month", "value": "2025-11"}
    row["entity"] = {"name": "household", "role": "universal_credit_household"}
    row["aggregation"] = {"method": "count"}
    row["observed_measure"]["unit"] = "count"
    row["source"]["source_name"] = "dwp"
    row["observed_measure"]["source_name"] = "dwp"
    row["layout"] = {
        "source_row_id": "gb_total",
        "measure_id": measure_id,
    }
    row["universe_constraints"] = {"domain": "uk_benefit_cap"}
    if constraints is not None:
        row["universe_constraints"]["constraints"] = constraints
    row["lineage"]["source_record_id"] = f"dwp.benefit_cap.{measure_id}"
    row["lineage"]["source_cell_keys"] = [f"cell-{measure_id}"]
    return row


def _dwp_uc_payment_distribution_fact(
    *,
    measure_id: str,
    band_id: str,
    value: float,
    lower: float,
    upper: float | None,
) -> dict:
    row = _consumer_fact(
        concept="uk_universal_credit.households",
        value=value,
        source_concept=(
            "dwp.universal_credit_households_by_monthly_award_amount_and_family_type"
        ),
    )
    row["period"] = {"type": "month", "value": "2025-05"}
    row["entity"] = {"name": "household", "role": "universal_credit_household"}
    row["aggregation"] = {"method": "count"}
    row["observed_measure"]["unit"] = "count"
    row["source"]["source_name"] = "dwp"
    row["observed_measure"]["source_name"] = "dwp"
    row["layout"] = {
        "source_row_id": band_id,
        "measure_id": measure_id,
    }
    constraints = [
        {
            "variable": "uk_universal_credit.monthly_award_band",
            "operator": "==",
            "value": band_id,
        },
        {
            "variable": "uk_universal_credit.monthly_award_amount",
            "operator": ">",
            "value": lower,
        },
        {
            "variable": "uk_universal_credit.family_type",
            "operator": "==",
            "value": measure_id,
        },
    ]
    if upper is not None:
        constraints.append(
            {
                "variable": "uk_universal_credit.monthly_award_amount",
                "operator": "<=",
                "value": upper,
            }
        )
    row["universe_constraints"] = {
        "domain": "uk_universal_credit",
        "constraints": constraints,
    }
    row["lineage"]["source_record_id"] = f"dwp.uc_payment_dist.{band_id}.{measure_id}"
    row["lineage"]["source_cell_keys"] = [f"cell-{band_id}-{measure_id}"]
    return row


def _dwp_two_child_limit_fact(
    *,
    concept: str,
    source_concept: str,
    measure_id: str,
    value: float,
    constraints: list[dict] | None = None,
) -> dict:
    row = _consumer_fact(
        concept=concept,
        value=value,
        source_concept=source_concept,
    )
    row["period"] = {"type": "calendar_year", "value": 2026}
    row["entity"] = {
        "name": "household" if concept.endswith("_households") else "person",
        "role": (
            "universal_credit_household"
            if concept.endswith("_households")
            else "child_in_universal_credit_household"
        ),
    }
    row["aggregation"] = {"method": "count"}
    row["observed_measure"]["unit"] = "count"
    row["source"]["source_name"] = "dwp"
    row["observed_measure"]["source_name"] = "dwp"
    row["layout"] = {
        "source_row_id": "not_receiving_child_element",
        "measure_id": measure_id,
    }
    row["universe_constraints"] = {
        "domain": "uk_universal_credit_two_child_limit",
        "constraints": [
            {
                "variable": "uk_universal_credit.two_child_limit_status",
                "operator": "==",
                "value": "not_receiving_child_element",
            },
            *(constraints or []),
        ],
    }
    row["lineage"]["source_record_id"] = f"dwp.two_child_limit.{measure_id}"
    row["lineage"]["source_cell_keys"] = [f"cell-{measure_id}"]
    return row


def _nts_vehicle_share_fact(
    *,
    source_row_id: str,
    value: float,
    operator: str,
    car_count: int,
) -> dict:
    row = _consumer_fact(
        concept="household_transport.car_or_van_availability_household_share",
        value=value,
        geography_id="E92000001",
        source_concept="dft_nts.household_car_availability_share",
    )
    row["period"] = {"type": "calendar_year", "value": 2024}
    row["entity"] = {"name": "household", "role": "private_household"}
    row["aggregation"] = {"method": "share"}
    row["observed_measure"]["unit"] = "share"
    row["source"]["source_name"] = "dft"
    row["observed_measure"]["source_name"] = "dft"
    row["layout"] = {
        "source_row_id": source_row_id,
        "measure_id": "household_share",
    }
    row["universe_constraints"] = {
        "domain": "household_transport",
        "constraints": [
            {
                "variable": "household.car_or_van_count",
                "operator": operator,
                "value": car_count,
            }
        ],
    }
    row["lineage"]["source_record_id"] = f"dft.nts.{source_row_id}"
    row["lineage"]["source_cell_keys"] = [f"cell-{source_row_id}"]
    return row


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))


def test_arch_provider_maps_obr_receipt_facts_to_targets(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _consumer_fact(
                concept="uk_public_sector.income_tax_receipts_accrued",
                value=331.4e9,
                source_concept="obr.income_tax_gross_of_tax_credits_accrued",
            ),
            _consumer_fact(
                concept="uk_public_sector.class_1_employee_nics_accrued",
                value=49.5e9,
                source_concept="obr.class_1_employee_nics_accrued",
            ),
            _consumer_fact(
                concept="uk_public_sector.unmapped_experimental_fact",
                value=1,
            ),
        ],
    )

    target_set = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025)
    )

    assert [target.name for target in target_set.targets] == [
        "obr/income_tax",
        "obr/ni_employee",
    ]

    income_tax = target_set.targets[0]
    assert income_tax.entity is EntityType.HOUSEHOLD
    assert income_tax.aggregation is TargetAggregation.SUM
    assert income_tax.measure == "income_tax"
    assert income_tax.filters == ()
    assert income_tax.source == "obr"
    assert income_tax.units == "gbp"
    assert income_tax.metadata["geographic_level"] == "national"
    assert income_tax.metadata["geo_code"] == "GBR"
    assert income_tax.metadata["source_record_id"].endswith(".all.amount")
    assert income_tax.metadata["source_cell_keys"] == ("cell-1",)


def test_arch_provider_preserves_country_geography_filters(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _consumer_fact(
                concept="uk_public_sector.council_tax_receipts_cash",
                value=45e9,
                geography_id="ENG",
                source_concept="obr.england_council_tax_receipts",
            )
        ],
    )

    target = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025)
    ).targets[0]

    assert target.name == "obr/council_tax_england"
    assert target.measure == "council_tax"
    assert target.filters[0].feature == "country"
    assert target.filters[0].operator is FilterOperator.EQ
    assert target.filters[0].value == "ENG"
    assert target.metadata["geographic_level"] == "country"


def test_arch_provider_maps_salary_sacrifice_count_constraints(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _salary_sacrifice_count_fact(source_row_id="all_users", value=7_700_000),
            _salary_sacrifice_count_fact(source_row_id="above_2000", value=3_300_000),
            _salary_sacrifice_count_fact(
                source_row_id="at_or_below_2000",
                value=4_300_000,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025, provider_filters={"sources": ["hmrc"]})
    ).targets

    assert [target.name for target in targets] == [
        "hmrc/salary_sacrifice_users_total",
        "hmrc/salary_sacrifice_users_above_cap",
        "hmrc/salary_sacrifice_users_below_cap",
    ]
    assert all(target.entity is EntityType.PERSON for target in targets)
    assert all(target.aggregation is TargetAggregation.COUNT for target in targets)
    assert all(target.measure is None for target in targets)

    total, above_cap, below_cap = targets
    assert total.filters[0].feature == "pension_contributions_via_salary_sacrifice"
    assert total.filters[0].operator is FilterOperator.GT
    assert total.filters[0].value == 0
    assert above_cap.filters[1].operator is FilterOperator.GT
    assert above_cap.filters[1].value == 2000
    assert below_cap.filters[1].operator is FilterOperator.LTE
    assert below_cap.filters[1].value == 2000


def test_arch_provider_maps_salary_sacrifice_relief_tax_year(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _salary_sacrifice_relief_fact(
                concept="uk_pension_tax_relief.income_tax_relief_from_salary_sacrifice",
                source_row_id="higher_rate",
                value=4_400_000_000,
            ),
            _salary_sacrifice_relief_fact(
                concept="uk_pension_tax_relief.nics_relief_from_salary_sacrifice",
                source_row_id="class_1_primary_employee",
                value=1_200_000_000,
            ),
            _salary_sacrifice_relief_fact(
                concept="uk_pension_tax_relief.nics_relief_from_salary_sacrifice",
                source_row_id="class_1_secondary_employer",
                value=2_900_000_000,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2024, provider_filters={"sources": ["hmrc"]})
    ).targets

    assert [target.name for target in targets] == [
        "hmrc/salary_sacrifice_it_relief_higher_rate",
        "hmrc/salary_sacrifice_employee_nics_relief",
        "hmrc/salary_sacrifice_employer_nics_relief",
    ]
    assert [target.measure for target in targets] == [
        "income_tax",
        "ni_employee",
        "ni_employer",
    ]
    assert all(target.period == 2024 for target in targets)


def test_arch_provider_projects_salary_sacrifice_relief_targets(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _salary_sacrifice_relief_fact(
                concept="uk_pension_tax_relief.income_tax_relief_from_salary_sacrifice",
                source_row_id="higher_rate",
                value=4_400_000_000,
            ),
            _salary_sacrifice_relief_fact(
                concept="uk_pension_tax_relief.nics_relief_from_salary_sacrifice",
                source_row_id="class_1_primary_employee",
                value=1_200_000_000,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025, provider_filters={"sources": ["hmrc"]})
    ).targets

    assert [target.name for target in targets] == [
        "hmrc/salary_sacrifice_it_relief_higher_rate",
        "hmrc/salary_sacrifice_employee_nics_relief",
    ]
    assert [target.value for target in targets] == [
        pytest.approx(4_532_000_000),
        pytest.approx(1_236_000_000),
    ]
    assert all(target.period == 2025 for target in targets)
    assert all(target.metadata["source_period_value"] == "2023-24" for target in targets)
    assert all(target.metadata["source_value"] > 0 for target in targets)
    assert all(target.metadata["target_base_year"] == 2024 for target in targets)
    assert all(target.metadata["target_growth_rate"] == 1.03 for target in targets)
    assert all(
        target.metadata["target_adjustment"]
        == "policyengine_salary_sacrifice_relief_growth_3_percent_from_2024_base"
        for target in targets
    )


def test_arch_provider_projects_obr_salary_sacrifice_user_targets(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _salary_sacrifice_count_fact(source_row_id="all_users", value=7_700_000),
            _salary_sacrifice_count_fact(source_row_id="above_2000", value=3_300_000),
            _salary_sacrifice_count_fact(
                source_row_id="at_or_below_2000",
                value=4_300_000,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2026, provider_filters={"sources": ["obr"]})
    ).targets

    assert [target.name for target in targets] == [
        "obr/salary_sacrifice_users_total",
        "obr/salary_sacrifice_users_above_cap",
        "obr/salary_sacrifice_users_below_cap",
    ]
    assert [target.value for target in targets] == [
        pytest.approx(7_700_000 * 1.024**2),
        pytest.approx(3_300_000 * 1.024**2),
        pytest.approx(4_300_000 * 1.024**2),
    ]
    assert all(target.source == "obr" for target in targets)
    assert all(target.period == 2026 for target in targets)
    assert all(target.aggregation is TargetAggregation.COUNT for target in targets)
    assert all(target.metadata["source_period_value"] == 2025 for target in targets)
    assert all(target.metadata["target_base_year"] == 2024 for target in targets)
    assert all(target.metadata["target_growth_rate"] == 1.024 for target in targets)
    assert all(
        target.metadata["target_source_label"]
        == "policyengine_uk_data_obr_static_target"
        for target in targets
    )


def test_arch_provider_projects_obr_salary_sacrifice_ni_relief_targets(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _salary_sacrifice_relief_fact(
                concept="uk_pension_tax_relief.nics_relief_from_salary_sacrifice",
                source_row_id="class_1_primary_employee",
                value=1_200_000_000,
            ),
            _salary_sacrifice_relief_fact(
                concept="uk_pension_tax_relief.nics_relief_from_salary_sacrifice",
                source_row_id="class_1_secondary_employer",
                value=2_900_000_000,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2026, provider_filters={"sources": ["obr"]})
    ).targets

    assert [target.name for target in targets] == [
        "obr/salary_sacrifice_employee_ni_relief",
        "obr/salary_sacrifice_employer_ni_relief",
    ]
    assert [target.value for target in targets] == [
        pytest.approx(1_200_000_000 * 1.03**2),
        pytest.approx(2_900_000_000 * 1.03**2),
    ]
    assert [target.measure for target in targets] == ["ni_employee", "ni_employer"]
    assert all(target.source == "obr" for target in targets)
    assert all(target.metadata["source_period_value"] == "2023-24" for target in targets)
    assert all(target.metadata["target_base_year"] == 2024 for target in targets)
    assert all(target.metadata["target_growth_rate"] == 1.03 for target in targets)
    assert all(
        target.metadata["target_adjustment"]
        == "policyengine_salary_sacrifice_ni_relief_growth_3_percent_from_2024_base"
        for target in targets
    )


def test_arch_provider_maps_private_school_student_count(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _private_school_pupil_fact(value=556_551),
        ],
    )

    target = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2024)
    ).targets[0]

    assert target.name == "obr/private_school_students"
    assert target.source == "isc"
    assert target.entity is EntityType.PERSON
    assert target.aggregation is TargetAggregation.COUNT
    assert target.measure is None
    assert target.filters[0].feature == "attends_private_school"
    assert target.filters[0].operator is FilterOperator.EQ
    assert target.filters[0].value is True
    assert target.metadata["concept"] == "isc.independent_school_pupil_count"
    assert (
        target.metadata["source_concept"]
        == "isc.census_2024.isc_member_school_pupils"
    )


def test_arch_provider_projects_obr_private_school_student_count(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(facts_path, [_private_school_pupil_fact(value=556_551)])

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2026, provider_filters={"sources": ["obr"]})
    ).targets

    assert [target.name for target in targets] == ["obr/private_school_students"]
    target = targets[0]
    assert target.value == 557_000
    assert target.source == "obr"
    assert target.period == 2026
    assert target.entity is EntityType.PERSON
    assert target.aggregation is TargetAggregation.COUNT
    assert target.filters[0].feature == "attends_private_school"
    assert target.metadata["source_value"] == 556_551
    assert target.metadata["source_period_value"] == 2024
    assert target.metadata["target_rounding_base"] == 1_000
    assert target.metadata["target_projection"] == "held_constant_from_latest_isc_census"
    assert (
        target.metadata["target_adjustment"]
        == "policyengine_static_private_school_count_rounded_to_1000"
    )


def test_arch_provider_maps_slc_borrower_counts(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _slc_borrower_fact(
                concept="uk_student_loans.borrowers_liable_to_repay",
                plan="plan_2",
                borrower_status="liable_to_repay",
                value=8_940_000,
            ),
            _slc_borrower_fact(
                concept="uk_student_loans.borrowers_above_repayment_threshold",
                plan="plan_5",
                borrower_status="above_repayment_threshold",
                value=0,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025)
    ).targets

    assert [target.name for target in targets] == [
        "slc/plan_2_borrowers_liable",
        "slc/plan_5_borrowers_above_threshold",
    ]
    assert all(target.entity is EntityType.PERSON for target in targets)
    assert all(target.aggregation is TargetAggregation.COUNT for target in targets)
    assert all(target.measure is None for target in targets)

    liable, above_threshold = targets
    assert liable.filters[0].feature == "country"
    assert liable.filters[0].value == "ENGLAND"
    assert liable.filters[1].feature == "student_loan_plan"
    assert liable.filters[1].operator is FilterOperator.EQ
    assert liable.filters[1].value == "PLAN_2"
    assert above_threshold.filters[1].feature == "student_loan_repayments"
    assert above_threshold.filters[1].operator is FilterOperator.GT
    assert above_threshold.filters[2].value == "PLAN_5"
    assert liable.metadata["geo_code"] == "ENGLAND"
    assert liable.metadata["source_geo_code"] == "E92000001"


def test_arch_provider_maps_slc_student_support_targets(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _slc_student_support_fact(
                concept="uk_student_support.maintenance_loan_recipients",
                source_row_id="all",
                measure_id="recipients",
                value=1_159_761,
                unit="count",
            ),
            _slc_student_support_fact(
                concept="uk_student_support.maintenance_loan_amount_paid",
                source_row_id="all",
                measure_id="amount_paid",
                value=8_591_659_718,
            ),
            _slc_student_support_fact(
                concept="uk_student_support.targeted_support_recipients",
                source_row_id="adult_dependants_grant",
                measure_id="recipients",
                value=18_611,
                unit="count",
            ),
            _slc_student_support_fact(
                concept="uk_student_support.targeted_support_amount_awarded",
                source_row_id="parents_learning_allowance",
                measure_id="amount_awarded",
                value=181_421_659,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025)
    ).targets

    assert [target.name for target in targets] == [
        "slc/maintenance_loan_recipients",
        "slc/maintenance_loan_spend",
        "slc/adult_dependants_grant_recipients",
        "slc/parents_learning_allowance_spend",
    ]
    assert [target.measure for target in targets] == [
        None,
        "maintenance_loan",
        None,
        "parents_learning_allowance",
    ]
    assert [target.metadata["variable"] for target in targets] == [
        "maintenance_loan",
        "maintenance_loan",
        "adult_dependants_grant",
        "parents_learning_allowance",
    ]
    assert targets[0].filters[1].feature == "maintenance_loan"
    assert targets[0].filters[1].operator is FilterOperator.GT
    assert targets[2].filters[1].feature == "adult_dependants_grant"
    assert targets[2].filters[1].operator is FilterOperator.GT
    assert targets[1].entity is EntityType.PERSON


def test_arch_provider_rolls_up_slc_repayment_components(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _slc_repayment_fact(
                measure_id="total_higher_education",
                value=5_018_231_834.95,
            ),
            _slc_repayment_fact(
                measure_id="plan_1",
                value=1_852_699_178.55,
                repayment_plan="plan_1",
            ),
            _slc_repayment_fact(
                measure_id="plan_2_full_time",
                value=2_683_104_312.03,
                repayment_plan="plan_2",
                course_mode="full_time",
            ),
            _slc_repayment_fact(
                measure_id="plan_2_part_time",
                value=95_149_049.61,
                repayment_plan="plan_2",
                course_mode="part_time",
            ),
            _slc_repayment_fact(
                measure_id="total_higher_education",
                value=203_305_148.38,
                geography_id="S92000003",
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025)
    ).targets

    assert [target.name for target in targets] == [
        "slc/student_loan_repayment/england",
        "slc/student_loan_repayment/england/plan_1",
        "slc/student_loan_repayment/scotland",
        "slc/student_loan_repayment/england/plan_2",
    ]

    england_total, plan_1, scotland, plan_2 = targets
    assert england_total.period == 2025
    assert england_total.filters[0].value == "ENGLAND"
    assert plan_1.filters[1].feature == "student_loan_plan"
    assert plan_1.filters[1].value == "PLAN_1"
    assert scotland.filters[0].value == "SCOTLAND"
    assert scotland.metadata["source_geo_code"] == "S92000003"
    assert plan_2.value == pytest.approx(2_778_253_361.64)
    assert plan_2.filters[0].value == "ENGLAND"
    assert plan_2.filters[1].value == "PLAN_2"
    assert plan_2.metadata["rollup"] is True
    assert plan_2.metadata["component_measure_ids"] == (
        "plan_2_full_time",
        "plan_2_part_time",
    )
    assert plan_2.metadata["source_record_ids"] == (
        "slc.repayments.plan_2_full_time",
        "slc.repayments.plan_2_part_time",
    )


def test_arch_provider_maps_ons_savings_and_scottish_child_payment(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _ons_savings_interest_fact(value=95_576_000_000),
            _scottish_child_payment_fact(value=471_000_000),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025)
    ).targets

    assert [target.name for target in targets] == [
        "ons/savings_interest_income",
        "sss/scottish_child_payment",
    ]
    assert all(target.entity is EntityType.PERSON for target in targets)
    assert [target.measure for target in targets] == [
        "savings_interest_income",
        "scottish_child_payment",
    ]

    savings, scottish_child_payment = targets
    assert savings.source == "ons"
    assert savings.filters == ()
    assert scottish_child_payment.period == 2025
    assert scottish_child_payment.source == "scottish_government"
    assert scottish_child_payment.filters[0].feature == "region"
    assert scottish_child_payment.filters[0].operator is FilterOperator.EQ
    assert scottish_child_payment.filters[0].value == "SCOTLAND"
    assert scottish_child_payment.metadata["geo_name"] == "Scotland"
    assert scottish_child_payment.metadata["period_type"] == "fiscal_year"


def test_arch_provider_projects_ons_savings_interest_from_latest_actual(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _ons_savings_interest_fact(value=95_576_000_000),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2026)
    ).targets

    assert [target.name for target in targets] == ["ons/savings_interest_income"]
    target = targets[0]
    assert target.value == 95_576_000_000
    assert target.period == 2026
    assert target.source == "ons"
    assert target.entity is EntityType.PERSON
    assert target.measure == "savings_interest_income"
    assert target.metadata["source_period_value"] == 2025
    assert target.metadata["target_base_year"] == 2025
    assert (
        target.metadata["target_projection"]
        == "held_constant_from_latest_ons_haxv_actual"
    )
    assert (
        target.metadata["target_adjustment"]
        == "policyengine_ons_savings_interest_held_constant_from_latest_actual"
    )


def test_arch_provider_maps_council_tax_band_counts(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _council_tax_band_fact(
                geography_id="E12000007",
                measure_id="band_d",
                value=775_300,
            ),
            _council_tax_band_fact(
                geography_id="S92000003",
                measure_id="total",
                value=2_721_347,
                source_name="scottish_government",
            ),
            _council_tax_band_fact(
                geography_id="E06000001",
                geography_level="local_authority",
                geography_name="Hartlepool UA",
                measure_id="band_a",
                value=24_090,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025)
    ).targets

    assert [target.name for target in targets] == [
        "voa/council_tax/LONDON/D",
        "voa/council_tax/SCOTLAND/total",
        "voa/council_tax/E06000001/A",
    ]
    assert all(target.entity is EntityType.HOUSEHOLD for target in targets)
    assert all(target.aggregation is TargetAggregation.COUNT for target in targets)
    assert all(target.measure is None for target in targets)

    london_band_d, scotland_total, hartlepool_band_a = targets
    assert london_band_d.filters[0].feature == "region"
    assert london_band_d.filters[0].value == "LONDON"
    assert london_band_d.filters[1].feature == "council_tax_band"
    assert london_band_d.filters[1].operator is FilterOperator.EQ
    assert london_band_d.filters[1].value == "D"
    assert london_band_d.metadata["geo_code"] == "LONDON"
    assert london_band_d.metadata["geo_name"] == "London"
    assert scotland_total.source == "scottish_government"
    assert len(scotland_total.filters) == 1
    assert scotland_total.filters[0].feature == "region"
    assert scotland_total.filters[0].operator is FilterOperator.EQ
    assert scotland_total.filters[0].value == "SCOTLAND"
    assert hartlepool_band_a.filters[0].feature == "local_authority"
    assert hartlepool_band_a.filters[0].operator is FilterOperator.EQ
    assert hartlepool_band_a.filters[0].value == "E06000001"
    assert hartlepool_band_a.filters[1].feature == "council_tax_band"
    assert hartlepool_band_a.filters[1].operator is FilterOperator.EQ
    assert hartlepool_band_a.filters[1].value == "A"
    assert hartlepool_band_a.metadata["geo_code"] == "E06000001"
    assert hartlepool_band_a.metadata["geo_name"] == "Hartlepool UA"


def test_arch_provider_maps_local_authority_band_d_amounts(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _council_tax_band_d_fact(
                geography_id="E08000038",
                geography_name="Barnsley",
                value=2_325.955,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2026)
    ).targets

    assert len(targets) == 1
    target = targets[0]
    assert target.name == "ons/council_tax_band_d/E08000016"
    assert target.entity is EntityType.HOUSEHOLD
    assert target.aggregation is TargetAggregation.MEAN
    assert target.measure == "council_tax_band_d_amount"
    assert target.value == 2_325.95
    assert target.source == "ons"
    assert target.filters[0].feature == "local_authority"
    assert target.filters[0].operator is FilterOperator.EQ
    assert target.filters[0].value == "E08000016"
    assert target.metadata["geo_code"] == "E08000016"
    assert target.metadata["source_geo_code"] == "E08000038"
    assert target.metadata["source_value"] == 2_325.955
    assert target.metadata["target_rounding"] == "round_to_2_decimal_places"
    assert target.metadata["period_type"] == "fiscal_year"


def test_arch_provider_maps_local_authority_council_tax_income(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(facts_path, [_council_tax_income_fact()])

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2026)
    ).targets

    assert len(targets) == 1
    target = targets[0]
    assert target.name == "housing/council_tax_net/W06000001"
    assert target.entity is EntityType.HOUSEHOLD
    assert target.aggregation is TargetAggregation.SUM
    assert target.measure == "council_tax_less_benefit"
    assert target.value == 63_114_620
    assert target.source == "stats_wales"
    assert target.filters[0].feature == "local_authority"
    assert target.filters[0].operator is FilterOperator.EQ
    assert target.filters[0].value == "W06000001"
    assert target.metadata["geo_code"] == "W06000001"
    assert target.metadata["period_type"] == "fiscal_year"


def test_arch_provider_rolls_up_english_council_tax_net_targets(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    taxbase_value = 70_806.73
    band_d_source_value = 2_325.955
    _write_jsonl(
        facts_path,
        [
            _council_tax_taxbase_fact(
                geography_id="E08000038",
                geography_name="Barnsley",
                value=taxbase_value,
            ),
            _council_tax_band_d_fact(
                geography_id="E08000038",
                geography_name="Barnsley",
                value=band_d_source_value,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(
            period=2026,
            names=("housing/council_tax_net/E08000016",),
        )
    ).targets

    assert len(targets) == 1
    target = targets[0]
    rounded_band_d = round(band_d_source_value, 2)
    assert target.name == "housing/council_tax_net/E08000016"
    assert target.entity is EntityType.HOUSEHOLD
    assert target.aggregation is TargetAggregation.SUM
    assert target.measure == "council_tax_less_benefit"
    assert target.value == pytest.approx(taxbase_value * rounded_band_d)
    assert target.source == "mhclg"
    assert target.units == "gbp"
    assert target.filters[0].feature == "local_authority"
    assert target.filters[0].operator is FilterOperator.EQ
    assert target.filters[0].value == "E08000016"
    assert target.metadata["geo_code"] == "E08000016"
    assert target.metadata["source_geo_code"] == "E08000038"
    assert target.metadata["source_record_id"] is None
    assert target.metadata["source_record_ids"] == (
        "mhclg_council_taxbase.cy2025.local_authority_taxbase_after_support."
        "e08000038.taxbase_after_council_tax_support",
        "mhclg_council_tax_levels.fy2026_27.local_authority_band_d."
        "e08000038.average_band_d",
    )
    assert target.metadata["source_cell_keys"] == ("taxbase-cell", "band-d-cell")
    assert target.metadata["source_row_keys"] == ("taxbase-row", "band-d-row")
    assert target.metadata["component_values"] == {
        "taxbase_after_council_tax_support": taxbase_value,
        "average_band_d_council_tax": rounded_band_d,
    }
    assert target.metadata["source_component_values"] == {
        "taxbase_after_council_tax_support": taxbase_value,
        "average_band_d_council_tax": band_d_source_value,
    }
    assert target.metadata["rollup"] is True
    assert (
        target.metadata["target_adjustment"]
        == "mhclg_taxbase_after_support_times_rounded_band_d_amount"
    )
    assert target.metadata["taxbase_period_value"] == 2025
    assert target.metadata["band_d_period_value"] == "2026-27"
    assert target.metadata["period_type"] == "fiscal_year"


def test_arch_provider_maps_hmrc_spi_income_band_targets(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _hmrc_spi_income_band_fact(
                concept="uk_personal_income.employment_income",
                measure_id="employment_income_amount",
                value=17_900_000_000,
            ),
            _hmrc_spi_income_band_fact(
                concept="uk_personal_income.self_employment_income_recipients",
                measure_id="self_employment_income_count",
                value=412_000,
            ),
            _hmrc_spi_income_band_fact(
                concept="uk_personal_income.property_income",
                measure_id="property_income_amount",
                value=8_000_000_000,
                lower=1_000_000,
                upper=None,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2023)
    ).targets

    assert [target.name for target in targets] == [
        "hmrc/employment_income_income_band_12_570_to_15_000",
        "hmrc/self_employment_income_count_income_band_12_570_to_15_000",
        "hmrc/property_income_income_band_1_000_000_to_inf",
    ]

    employment, self_employment_count, property_income = targets
    assert employment.entity is EntityType.PERSON
    assert employment.aggregation is TargetAggregation.SUM
    assert employment.measure == "employment_income"
    assert employment.source == "hmrc_spi"
    assert [(f.feature, f.operator, f.value) for f in employment.filters] == [
        ("total_income", FilterOperator.GTE, 12_570),
        ("total_income", FilterOperator.LT, 15_000),
    ]

    assert self_employment_count.entity is EntityType.PERSON
    assert self_employment_count.aggregation is TargetAggregation.COUNT
    assert self_employment_count.measure is None
    assert [(f.feature, f.operator, f.value) for f in self_employment_count.filters] == [
        ("total_income", FilterOperator.GTE, 12_570),
        ("total_income", FilterOperator.LT, 15_000),
        ("self_employment_income", FilterOperator.GT, 0),
    ]

    assert property_income.value == pytest.approx(15_200_000_000)
    assert property_income.measure == "property_income"
    assert len(property_income.filters) == 1
    assert property_income.filters[0].feature == "total_income"
    assert property_income.filters[0].operator is FilterOperator.GTE
    assert property_income.filters[0].value == 1_000_000
    assert property_income.metadata["source_value"] == 8_000_000_000
    assert (
        property_income.metadata["target_adjustment"]
        == "policyengine_property_income_scale_1_9"
    )


def test_arch_provider_maps_ons_tenure_counts(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _ons_tenure_fact(
                measure_id="owned_with_mortgage",
                value=6_986_996,
            ),
            _ons_tenure_fact(
                measure_id="social_rent",
                value=4_274_613,
            ),
            _ons_tenure_fact(
                measure_id="total",
                value=25_616_116,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2024)
    ).targets

    assert [target.name for target in targets] == [
        "ons/tenure_england_owned_with_mortgage",
        "ons/tenure_england_social_rent",
        "ons/tenure_england_total",
    ]
    assert all(target.entity is EntityType.HOUSEHOLD for target in targets)
    assert all(target.aggregation is TargetAggregation.COUNT for target in targets)
    assert all(target.measure is None for target in targets)

    mortgage, social_rent, total = targets
    assert [(f.feature, f.operator, f.value) for f in mortgage.filters] == [
        ("country", FilterOperator.EQ, "ENGLAND"),
        ("tenure_type", FilterOperator.EQ, "OWNED_WITH_MORTGAGE"),
    ]
    assert [(f.feature, f.operator, f.value) for f in social_rent.filters] == [
        ("country", FilterOperator.EQ, "ENGLAND"),
        (
            "tenure_type",
            FilterOperator.IN,
            ("RENT_FROM_COUNCIL", "RENT_FROM_HA"),
        ),
    ]
    assert total.filters[0].feature == "country"
    assert total.filters[0].value == "ENGLAND"
    assert len(total.filters) == 1
    assert total.metadata["geo_code"] == "ENGLAND"
    assert total.metadata["source_geo_code"] == "E92000001"


def test_arch_provider_maps_ons_household_type_counts(tmp_path: Path) -> None:
    source_values = {
        "lone_under_65": 4_126_000,
        "lone_65_or_over": 4_307_000,
        "unrelated_adults": 774_000,
        "couple_no_children": 8_135_000,
        "couple_1_to_2_dependent_children": 5_209_000,
        "couple_3_plus_dependent_children": 963_000,
        "couple_non_dependent_children_only": 1_798_000,
        "lone_parent_dependent_children": 1_881_000,
        "lone_parent_non_dependent_children_only": 1_160_000,
        "multi_family": 254_000,
    }
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _ons_household_type_fact(
                source_row_id=source_row_id,
                value=value,
            )
            for source_row_id, value in source_values.items()
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2024, provider_filters={"concepts": ["uk_households.household_count"]})
    ).targets

    assert [target.name for target in targets] == [
        "ons/lone_households_under_65",
        "ons/lone_households_over_65",
        "ons/unrelated_adult_households",
        "ons/couple_no_children_households",
        "ons/couple_under_3_children_households",
        "ons/couple_3_plus_children_households",
        "ons/couple_non_dependent_children_only_households",
        "ons/lone_parent_dependent_children_households",
        "ons/lone_parent_non_dependent_children_households",
        "ons/multi_family_households",
    ]
    assert [target.value for target in targets] == list(source_values.values())
    assert all(target.entity is EntityType.HOUSEHOLD for target in targets)
    assert all(target.aggregation is TargetAggregation.COUNT for target in targets)
    assert all(target.measure is None for target in targets)
    assert all(target.source == "ons" for target in targets)
    assert all(target.units == "count" for target in targets)
    assert all(target.metadata["geographic_level"] == "national" for target in targets)
    assert all(target.metadata["geo_code"] == "GBR" for target in targets)

    lone_under_65, _, unrelated, _, couple_children, _, _, lone_parent, _, multi = (
        targets
    )
    assert [(f.feature, f.operator, f.value) for f in lone_under_65.filters] == [
        ("family_type", FilterOperator.EQ, "SINGLE"),
        ("num_children", FilterOperator.EQ, 0),
        ("age", FilterOperator.LT, 65),
    ]
    assert [(f.feature, f.operator, f.value) for f in unrelated.filters] == [
        ("family_type", FilterOperator.EQ, "SINGLE"),
        ("num_children", FilterOperator.EQ, 0),
        ("household_person_count", FilterOperator.GT, 1),
    ]
    assert [(f.feature, f.operator, f.value) for f in couple_children.filters] == [
        ("family_type", FilterOperator.EQ, "COUPLE_WITH_CHILDREN"),
        ("num_children", FilterOperator.GTE, 1),
        ("num_children", FilterOperator.LTE, 2),
    ]
    assert [(f.feature, f.operator, f.value) for f in lone_parent.filters] == [
        ("family_type", FilterOperator.EQ, "LONE_PARENT"),
        ("num_children", FilterOperator.GT, 0),
    ]
    assert [(f.feature, f.operator, f.value) for f in multi.filters] == [
        ("household_num_benunits", FilterOperator.GT, 1),
    ]


def test_arch_provider_maps_ehs_social_rent_rate_to_pe_target(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(facts_path, [_ehs_social_rent_fact()])

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025, provider_filters={"sources": ["ehs"]})
    ).targets

    assert len(targets) == 1
    target = targets[0]
    assert target.name == "housing/rent_social"
    assert target.entity is EntityType.HOUSEHOLD
    assert target.value == 30_680_000_000
    assert target.measure == "rent"
    assert target.aggregation is TargetAggregation.SUM
    assert target.source == "ehs"
    assert target.units == "gbp"
    assert [(f.feature, f.operator, f.value) for f in target.filters] == [
        (
            "tenure_type",
            FilterOperator.IN,
            ("RENT_FROM_COUNCIL", "RENT_FROM_HA"),
        ),
    ]
    assert target.metadata["variable"] == "rent"
    assert target.metadata["geographic_level"] == "national"
    assert target.metadata["geo_code"] == "GBR"
    assert target.metadata["source_geo_code"] == "E92000001"
    assert target.metadata["source_period_value"] == "2023-24"
    assert target.metadata["source_value"] == 118
    assert target.metadata["source_unit"] == "gbp_per_week"
    assert target.metadata["target_weeks_per_year"] == 52
    assert target.metadata["target_household_base"] == 5_000_000
    assert (
        target.metadata["target_adjustment"]
        == "policyengine_ehs_weekly_social_rent_times_52_times_uk_social_renter_base"
    )
    assert (
        target.metadata["target_proxy"]
        == "england_ehs_social_rent_rate_applied_to_policyengine_uk_social_renter_base"
    )


def test_arch_provider_maps_ons_private_rent_rate_to_pe_target(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(facts_path, [_ons_private_rent_fact()])

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025, provider_filters={"sources": ["ehs"]})
    ).targets

    assert len(targets) == 1
    target = targets[0]
    assert target.name == "housing/rent_private"
    assert target.entity is EntityType.HOUSEHOLD
    assert target.value == 89_035_200_000
    assert target.measure == "rent"
    assert target.aggregation is TargetAggregation.SUM
    assert target.source == "ehs"
    assert target.units == "gbp"
    assert [(f.feature, f.operator, f.value) for f in target.filters] == [
        ("tenure_type", FilterOperator.EQ, "RENT_PRIVATELY"),
    ]
    assert target.metadata["variable"] == "rent"
    assert target.metadata["geographic_level"] == "national"
    assert target.metadata["geo_code"] == "GBR"
    assert target.metadata["source_geo_code"] == "GBR"
    assert target.metadata["source_period_value"] == "2026-02"
    assert target.metadata["source_value"] == 1_374
    assert target.metadata["source_unit"] == "gbp_per_month"
    assert target.metadata["target_months_per_year"] == 12
    assert target.metadata["target_household_base"] == 5_400_000
    assert (
        target.metadata["target_adjustment"]
        == "policyengine_prhi_monthly_private_rent_times_12_times_uk_private_renter_base"
    )
    assert (
        target.metadata["target_proxy"]
        == "ons_prhi_uk_private_rent_rate_applied_to_policyengine_uk_private_renter_base"
    )


def test_arch_provider_maps_ons_land_value_profile_to_pe_targets(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _ons_land_value_fact(
                source_row_id="total_economy",
                value=7_117_771_000_000,
            ),
            _ons_land_value_fact(
                source_row_id="households",
                value=4_559_831_000_000,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(
            period=2025,
            provider_filters={
                "sources": ["ons"],
                "concepts": ["uk_wealth.land_value"],
            },
        )
    ).targets

    household_share = 4_309_138_000_000 / (
        4_309_138_000_000 + 1_757_818_000_000
    )
    corporate_share = 1_757_818_000_000 / (
        4_309_138_000_000 + 1_757_818_000_000
    )

    assert [target.name for target in targets] == [
        "ons/household_land_value",
        "ons/corporate_land_value",
        "ons/land_value",
    ]
    assert [target.value for target in targets] == [
        pytest.approx(7_100_000_000_000 * household_share),
        pytest.approx(7_100_000_000_000 * corporate_share),
        7_100_000_000_000,
    ]
    assert all(target.entity is EntityType.HOUSEHOLD for target in targets)
    assert all(target.aggregation is TargetAggregation.SUM for target in targets)
    assert [target.measure for target in targets] == [
        "household_land_value",
        "corporate_land_value",
        "land_value",
    ]
    assert all(target.source == "ons" for target in targets)
    assert all(target.units == "gbp" for target in targets)
    assert all(target.filters == () for target in targets)

    household, corporate, total = targets
    assert household.metadata["source_record_id"] == (
        "ons_nbs.cy2024.total_economy_land.total_economy.land_value"
    )
    assert household.metadata["source_value"] == 7_117_771_000_000
    assert household.metadata["target_total_land_value"] == 7_100_000_000_000
    assert household.metadata["target_share_base_year"] == 2020
    assert household.metadata["target_sector_share"] == pytest.approx(household_share)
    assert (
        household.metadata["target_split"]
        == "policyengine_2020_household_corporate_land_shares"
    )
    assert (
        household.metadata["target_projection"]
        == "held_constant_from_2024_ons_total_land_value"
    )
    assert corporate.metadata["target_sector_share"] == pytest.approx(corporate_share)
    assert total.metadata["variable"] == "land_value"
    assert "target_split" not in total.metadata


def test_arch_provider_maps_regional_land_profile_to_pe_region_targets(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _ons_land_value_fact(
                source_row_id="total_economy",
                value=7_117_771_000_000,
            ),
            _ons_regional_land_profile_fact(
                region="NORTH_EAST",
                measure_id="avg_house_price",
                value=165_257,
            ),
            _ons_regional_land_profile_fact(
                region="NORTH_EAST",
                measure_id="dwellings",
                value=1_280_700,
            ),
            _ons_regional_land_profile_fact(
                region="LONDON",
                measure_id="avg_house_price",
                value=551_294,
            ),
            _ons_regional_land_profile_fact(
                region="LONDON",
                measure_id="dwellings",
                value=3_813_790,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(
            period=2025,
            provider_filters={
                "sources": ["ons"],
                "concepts": ["uk_wealth.land_value"],
            },
        )
    ).targets

    household_share = 4_309_138_000_000 / (
        4_309_138_000_000 + 1_757_818_000_000
    )
    household_land = 7_100_000_000_000 * household_share
    north_east_wealth = 165_257 * 1_280_700
    london_wealth = 551_294 * 3_813_790
    total_profile_wealth = north_east_wealth + london_wealth
    north_east_share = north_east_wealth / total_profile_wealth
    london_share = london_wealth / total_profile_wealth

    assert [target.name for target in targets] == [
        "ons/household_land_value",
        "ons/corporate_land_value",
        "ons/land_value",
        "ons/household_land_value/NORTH_EAST",
        "ons/household_land_value/LONDON",
    ]
    regional = {
        target.name.removeprefix("ons/household_land_value/"): target
        for target in targets
        if target.name.startswith("ons/household_land_value/")
    }
    assert regional["NORTH_EAST"].value == pytest.approx(
        household_land * north_east_share
    )
    assert regional["LONDON"].value == pytest.approx(household_land * london_share)
    assert all(target.entity is EntityType.HOUSEHOLD for target in regional.values())
    assert all(
        target.aggregation is TargetAggregation.SUM for target in regional.values()
    )
    assert all(target.measure == "household_land_value" for target in regional.values())
    assert all(target.filters == () for target in regional.values())

    north_east = regional["NORTH_EAST"]
    assert north_east.metadata["geographic_level"] == "region"
    assert north_east.metadata["geo_code"] is None
    assert north_east.metadata["geo_name"] == "NORTH_EAST"
    assert north_east.metadata["source_record_id"] == (
        "ons_nbs.cy2024.total_economy_land.total_economy.land_value"
    )
    assert north_east.metadata["source_record_ids"] == (
        "ons_nbs.cy2024.total_economy_land.total_economy.land_value",
        "ons.cy2025.policyengine_uk_regional_land_profile."
        "NORTH_EAST.avg_house_price",
        "ons.cy2025.policyengine_uk_regional_land_profile.NORTH_EAST.dwellings",
    )
    assert north_east.metadata["target_regional_share"] == pytest.approx(
        north_east_share
    )
    assert (
        north_east.metadata["target_regional_profile"]
        == "policyengine_uk_data_regional_land_values_csv"
    )
    assert (
        north_east.metadata["target_regional_profile_formula"]
        == "avg_house_price_times_dwellings_share_of_total"
    )
    assert north_east.metadata["target_region_property_wealth"] == north_east_wealth
    assert north_east.metadata["target_region_avg_house_price"] == 165_257
    assert north_east.metadata["target_region_dwellings"] == 1_280_700


def test_arch_provider_maps_ons_and_nrs_demographic_counts(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _ons_population_projection_fact(
                source_row_id="all",
                value=69_867_979,
            ),
            _ons_population_projection_fact(
                source_row_id="female_0_14",
                value=5_575_339,
                constraints=[
                    {
                        "variable": "person.age",
                        "operator": "<",
                        "value": 15,
                    },
                    {
                        "variable": "person.gender",
                        "operator": "==",
                        "value": "female",
                    },
                    {
                        "variable": "person.age",
                        "operator": ">=",
                        "value": 0,
                    },
                ],
            ),
            _nrs_under_16_fact(value=896_833),
            _nrs_live_birth_fact(value=45_763),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery()
    ).targets

    assert [target.name for target in targets] == [
        "ons/uk_population",
        "ons/female_0_14",
        "ons/scotland_children_under_16",
        "ons/scotland_babies_under_1",
    ]
    assert all(target.entity is EntityType.PERSON for target in targets)
    assert all(target.aggregation is TargetAggregation.COUNT for target in targets)
    assert all(target.measure is None for target in targets)

    uk_population, female_0_14, scotland_under_16, scotland_babies = targets
    assert uk_population.filters == ()
    assert [(f.feature, f.operator, f.value) for f in female_0_14.filters] == [
        ("age", FilterOperator.GTE, 0),
        ("age", FilterOperator.LT, 15),
        ("gender", FilterOperator.EQ, "FEMALE"),
    ]
    assert [(f.feature, f.operator, f.value) for f in scotland_under_16.filters] == [
        ("country", FilterOperator.EQ, "SCOTLAND"),
        ("age", FilterOperator.GTE, 0),
        ("age", FilterOperator.LT, 16),
    ]
    assert [(f.feature, f.operator, f.value) for f in scotland_babies.filters] == [
        ("country", FilterOperator.EQ, "SCOTLAND"),
        ("age", FilterOperator.GTE, 0),
        ("age", FilterOperator.LT, 1),
    ]
    assert (
        scotland_babies.metadata["target_proxy"]
        == "nrs_live_birth_count_for_babies_under_1"
    )


def test_arch_provider_maps_policyengine_demographics_profile_names(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    regional_age = _ons_population_projection_fact(
        source_row_id="east_age_0_9",
        value=723_000,
    )
    regional_age["source"]["source_table"] = (
        "PolicyEngine UK demographics.csv target profile extracted from "
        "ONS subnational projections and NRS Scotland inputs"
    )
    regional_age["observed_measure"]["source_table"] = regional_age["source"][
        "source_table"
    ]
    _write_jsonl(facts_path, [regional_age])

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025)
    ).targets

    assert [target.name for target in targets] == ["ons/east_age_0_9"]
    assert targets[0].value == 723_000
    assert targets[0].filters == ()
    assert (
        targets[0].metadata["target_profile"]
        == "policyengine_uk_data_demographics_csv"
    )


def test_arch_provider_maps_dwp_claimant_counts(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _dwp_pip_daily_living_fact(
                award_status="enhanced",
                value=1_608_000,
            ),
            _dwp_pip_daily_living_fact(
                award_status="standard",
                value=1_283_000,
            ),
            _dwp_benefit_claimants_fact(
                source_concept="dwp.benefit_claimants_by_benefit_type",
                source_row_id="state_pension",
                value=13_212_000,
            ),
            _dwp_benefit_claimants_fact(
                source_concept="dwp.benefit_claimants_by_benefit_type",
                source_row_id="employment_and_support_allowance",
                value=999_000,
            ),
            _dwp_benefit_claimants_fact(
                source_concept=(
                    "dwp.employment_and_support_allowance_claimants_by_claim_type"
                ),
                source_row_id="contributions_based",
                value=620_000,
            ),
            _dwp_benefit_claimants_fact(
                source_concept=(
                    "dwp.employment_and_support_allowance_claimants_by_claim_type"
                ),
                source_row_id="income_related",
                value=180_000,
            ),
            _dwp_benefit_claimants_fact(
                source_concept="dwp.benefit_claimants_by_benefit_type",
                source_row_id="jobseekers_allowance",
                value=71_000,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025)
    ).targets

    assert [target.name for target in targets] == [
        "dwp/pip_dl_enhanced_claimants",
        "dwp/pip_dl_standard_claimants",
        "dwp/esa_claimants",
        "dwp/esa_contrib_claimants",
        "dwp/esa_income_claimants",
        "dwp/jsa_claimants",
    ]
    assert all(target.aggregation is TargetAggregation.COUNT for target in targets)
    assert all(target.measure is None for target in targets)

    pip_enhanced, pip_standard, esa, esa_contrib, esa_income, jsa = targets
    assert pip_enhanced.entity is EntityType.PERSON
    assert [(f.feature, f.operator, f.value) for f in pip_enhanced.filters] == [
        ("pip_dl_category", FilterOperator.EQ, "ENHANCED"),
    ]
    assert pip_standard.filters[0].value == "STANDARD"
    assert (
        pip_standard.metadata["target_scope"]
        == "dwp_england_wales_abroad_working_age_normal_rules"
    )

    assert esa.entity is EntityType.BENEFIT_UNIT
    assert esa.filters[0].feature == "esa"
    assert esa.filters[0].operator is FilterOperator.GT
    assert esa.filters[0].value == 0
    assert esa_contrib.entity is EntityType.PERSON
    assert esa_contrib.filters[0].feature == "esa_contrib"
    assert esa_income.entity is EntityType.BENEFIT_UNIT
    assert esa_income.filters[0].feature == "esa_income"
    assert jsa.entity is EntityType.PERSON
    assert jsa.filters[0].feature == "jsa_contrib"


def test_arch_provider_maps_benefit_cap_count_and_reduction_rollup(
    tmp_path: Path,
) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _dwp_benefit_cap_fact(measure_id="total", value=110_637),
            _dwp_benefit_cap_fact(
                measure_id="up_to_100",
                value=10,
                constraints=[
                    {
                        "variable": "uk_benefit_cap.monthly_reduction_amount",
                        "operator": "<=",
                        "value": 100,
                    }
                ],
            ),
            _dwp_benefit_cap_fact(
                measure_id="100_01_to_200",
                value=20,
                constraints=[
                    {
                        "variable": "uk_benefit_cap.monthly_reduction_amount",
                        "operator": ">",
                        "value": 100,
                    },
                    {
                        "variable": "uk_benefit_cap.monthly_reduction_amount",
                        "operator": "<=",
                        "value": 200,
                    },
                ],
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025)
    ).targets

    assert [target.name for target in targets] == [
        "dwp/benefit_capped_households",
        "dwp/benefit_cap_total_reduction",
    ]

    capped_count, total_reduction = targets
    assert capped_count.entity is EntityType.HOUSEHOLD
    assert capped_count.aggregation is TargetAggregation.COUNT
    assert capped_count.measure is None
    assert [(f.feature, f.operator, f.value) for f in capped_count.filters] == [
        ("benefit_cap_reduction", FilterOperator.GT, 0),
    ]

    assert total_reduction.entity is EntityType.HOUSEHOLD
    assert total_reduction.aggregation is TargetAggregation.SUM
    assert total_reduction.measure == "benefit_cap_reduction"
    assert total_reduction.units == "gbp"
    assert total_reduction.value == 42_000
    assert total_reduction.metadata["rollup"] is True
    assert total_reduction.metadata["component_measure_ids"] == (
        "up_to_100",
        "100_01_to_200",
    )
    assert total_reduction.metadata["source_record_ids"] == (
        "dwp.benefit_cap.up_to_100",
        "dwp.benefit_cap.100_01_to_200",
    )
    assert total_reduction.metadata["source_midpoint_annualized_value"] == pytest.approx(
        42_001.8
    )
    assert (
        total_reduction.metadata["target_adjustment"]
        == "monthly_band_midpoint_annualized_floor_to_1000"
    )


def test_arch_provider_maps_uc_payment_distribution(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _dwp_uc_payment_distribution_fact(
                measure_id="single_no_children",
                band_id="0_01_to_100",
                value=42,
                lower=0,
                upper=100,
            ),
            _dwp_uc_payment_distribution_fact(
                measure_id="single_with_children",
                band_id="100_01_to_200",
                value=99,
                lower=100,
                upper=200,
            ),
            _dwp_uc_payment_distribution_fact(
                measure_id="couple_with_children",
                band_id="2500_01_or_over",
                value=7,
                lower=2500,
                upper=None,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2025)
    ).targets

    assert [target.name for target in targets] == [
        "dwp/uc_payment_dist/SINGLE_annual_payment_0_to_1_200",
        "dwp/uc_payment_dist/LONE_PARENT_annual_payment_1_200_to_2_400",
        "dwp/uc_payment_dist/COUPLE_WITH_CHILDREN_annual_payment_nan_to_nan",
    ]
    assert all(target.entity is EntityType.HOUSEHOLD for target in targets)
    assert all(target.aggregation is TargetAggregation.COUNT for target in targets)
    assert all(target.measure is None for target in targets)
    assert [target.value for target in targets] == [42, 99, 7]

    single, lone_parent, top_band = targets
    assert [(f.feature, f.operator, f.value) for f in single.filters] == [
        ("universal_credit", FilterOperator.GTE, pytest.approx(0.12)),
        ("universal_credit", FilterOperator.LT, 1200.0),
        ("family_type", FilterOperator.EQ, "SINGLE"),
    ]
    assert [(f.feature, f.operator, f.value) for f in lone_parent.filters] == [
        ("universal_credit", FilterOperator.GTE, pytest.approx(1200.12)),
        ("universal_credit", FilterOperator.LT, 2400.0),
        ("family_type", FilterOperator.EQ, "LONE_PARENT"),
    ]
    assert [(f.feature, f.operator, f.value) for f in top_band.filters] == [
        ("universal_credit", FilterOperator.GTE, pytest.approx(30000.12)),
        ("family_type", FilterOperator.EQ, "COUPLE_WITH_CHILDREN"),
    ]
    assert top_band.metadata["source_record_id"] == (
        "dwp.uc_payment_dist.2500_01_or_over.couple_with_children"
    )


def test_arch_provider_maps_two_child_limit_targets(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    child_count_constraint = {
        "variable": "uk_household.dependent_child_count_category",
        "operator": "==",
        "value": "6_plus",
    }
    adult_pip_constraint = {
        "variable": "uk_universal_credit.health_disability_entitlement",
        "operator": "==",
        "value": "claimant_pip",
    }
    disabled_child_constraint = {
        "variable": "uk_universal_credit.health_disability_entitlement",
        "operator": "==",
        "value": "disabled_child_element",
    }
    _write_jsonl(
        facts_path,
        [
            _dwp_two_child_limit_fact(
                concept="uk_universal_credit.two_child_limit_households",
                source_concept=(
                    "dwp.universal_credit_households_affected_by_two_child_limit_policy"
                ),
                measure_id="households",
                value=453_600,
            ),
            _dwp_two_child_limit_fact(
                concept=(
                    "uk_universal_credit.two_child_limit_children_within_households"
                ),
                source_concept=(
                    "dwp.children_within_universal_credit_households_affected_by_two_child_limit_policy"
                ),
                measure_id="children_within_households",
                value=1_613_980,
            ),
            _dwp_two_child_limit_fact(
                concept="uk_universal_credit.two_child_limit_affected_children",
                source_concept="dwp.children_affected_by_two_child_limit_policy",
                measure_id="affected_children",
                value=580_400,
            ),
            _dwp_two_child_limit_fact(
                concept=(
                    "uk_universal_credit.two_child_limit_children_within_households"
                ),
                source_concept=(
                    "dwp.children_within_universal_credit_households_affected_by_two_child_limit_policy_by_children_in_household"
                ),
                measure_id="children_within_households_6_plus_children",
                value=118_670,
                constraints=[child_count_constraint],
            ),
            _dwp_two_child_limit_fact(
                concept="uk_universal_credit.two_child_limit_affected_children",
                source_concept=(
                    "dwp.children_affected_by_two_child_limit_policy_by_children_in_household"
                ),
                measure_id="affected_children_6_plus_children",
                value=46_070,
                constraints=[child_count_constraint],
            ),
            _dwp_two_child_limit_fact(
                concept="uk_universal_credit.two_child_limit_households",
                source_concept=(
                    "dwp.universal_credit_households_affected_by_two_child_limit_policy_by_health_disability_entitlement"
                ),
                measure_id="claimant_pip",
                value=62_260,
                constraints=[adult_pip_constraint],
            ),
            _dwp_two_child_limit_fact(
                concept=(
                    "uk_universal_credit.two_child_limit_children_within_households"
                ),
                source_concept=(
                    "dwp.children_within_universal_credit_households_affected_by_two_child_limit_policy_by_health_disability_entitlement"
                ),
                measure_id="claimant_pip",
                value=225_320,
                constraints=[adult_pip_constraint],
            ),
            _dwp_two_child_limit_fact(
                concept="uk_universal_credit.two_child_limit_households",
                source_concept=(
                    "dwp.universal_credit_households_affected_by_two_child_limit_policy_by_health_disability_entitlement"
                ),
                measure_id="disabled_child_element",
                value=124_560,
                constraints=[disabled_child_constraint],
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2026)
    ).targets

    assert [target.name for target in targets] == [
        "dwp/uc/two_child_limit/households_affected",
        "dwp/uc/two_child_limit/children_in_affected_households",
        "dwp/uc/two_child_limit/children_affected",
        "dwp/uc/two_child_limit/6_children_households_total_children",
        "dwp/uc/two_child_limit/adult_pip_households",
        "dwp/uc/two_child_limit/adult_pip_children",
        "dwp/uc/two_child_limit/disabled_child_element_households",
    ]
    assert all(target.aggregation is TargetAggregation.COUNT for target in targets)
    assert all(target.measure is None for target in targets)

    households, children_in_households, children_affected = targets[:3]
    assert households.entity is EntityType.HOUSEHOLD
    assert households.metadata["variable"] == "uc_is_child_limit_affected"
    assert [(f.feature, f.operator, f.value) for f in households.filters] == [
        ("universal_credit", FilterOperator.GT, 0),
        ("uc_is_child_limit_affected", FilterOperator.GT, 0),
    ]
    assert children_in_households.entity is EntityType.PERSON
    assert children_in_households.metadata["variable"] == "is_child"
    assert [(f.feature, f.operator, f.value) for f in children_in_households.filters] == [
        ("universal_credit", FilterOperator.GT, 0),
        ("uc_is_child_limit_affected", FilterOperator.GT, 0),
        ("is_child", FilterOperator.EQ, True),
    ]
    assert children_affected.entity is EntityType.PERSON
    assert children_affected.metadata["variable"] == "uc_is_child_limit_affected"

    child_count_target = targets[3]
    assert [(f.feature, f.operator, f.value) for f in child_count_target.filters] == [
        ("universal_credit", FilterOperator.GT, 0),
        ("uc_is_child_limit_affected", FilterOperator.GT, 0),
        ("num_children", FilterOperator.GTE, 6),
        ("is_child", FilterOperator.EQ, True),
    ]
    assert [(f.feature, f.operator, f.value) for f in targets[4].filters] == [
        ("universal_credit", FilterOperator.GT, 0),
        ("uc_is_child_limit_affected", FilterOperator.GT, 0),
        ("pip", FilterOperator.GT, 0),
    ]
    assert [(f.feature, f.operator, f.value) for f in targets[5].filters] == [
        ("universal_credit", FilterOperator.GT, 0),
        ("uc_is_child_limit_affected", FilterOperator.GT, 0),
        ("pip", FilterOperator.GT, 0),
        ("is_child", FilterOperator.EQ, True),
    ]
    assert targets[6].metadata["variable"] == "uc_individual_disabled_child_element"
    assert [(f.feature, f.operator, f.value) for f in targets[6].filters] == [
        ("universal_credit", FilterOperator.GT, 0),
        ("uc_is_child_limit_affected", FilterOperator.GT, 0),
        ("uc_individual_disabled_child_element", FilterOperator.GT, 0),
    ]


def test_arch_provider_maps_nts_vehicle_share_targets(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _nts_vehicle_share_fact(
                source_row_id="no_car_or_van",
                value=0.22,
                operator="==",
                car_count=0,
            ),
            _nts_vehicle_share_fact(
                source_row_id="one_car_or_van",
                value=0.44,
                operator="==",
                car_count=1,
            ),
            _nts_vehicle_share_fact(
                source_row_id="two_or_more_cars_or_vans",
                value=0.34,
                operator=">=",
                car_count=2,
            ),
        ],
    )

    targets = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(period=2024, provider_filters={"sources": ["nts"]})
    ).targets

    assert [target.name for target in targets] == [
        "nts/households_no_vehicle",
        "nts/households_one_vehicle",
        "nts/households_two_plus_vehicles",
    ]
    assert [target.value for target in targets] == [
        6_512_000,
        13_024_000,
        10_064_000,
    ]
    assert all(target.source == "nts" for target in targets)
    assert all(target.units == "count" for target in targets)
    assert all(target.aggregation is TargetAggregation.COUNT for target in targets)
    assert all(target.measure is None for target in targets)
    assert all(target.metadata["geographic_level"] == "national" for target in targets)
    assert all(target.metadata["geo_code"] == "GBR" for target in targets)
    assert all(target.metadata["source_geo_code"] == "E92000001" for target in targets)
    assert [(f.feature, f.operator, f.value) for f in targets[0].filters] == [
        ("num_vehicles", FilterOperator.EQ, 0),
    ]
    assert [(f.feature, f.operator, f.value) for f in targets[2].filters] == [
        ("num_vehicles", FilterOperator.GTE, 2),
    ]
    assert targets[0].metadata["source_value"] == 0.22
    assert targets[0].metadata["target_household_base"] == 29_600_000
    assert (
        targets[0].metadata["target_adjustment"]
        == "policyengine_nts_share_times_uk_household_base"
    )
    assert (
        targets[0].metadata["target_proxy"]
        == "england_nts_rate_applied_to_policyengine_uk_household_base"
    )


def test_arch_provider_applies_provider_filters(tmp_path: Path) -> None:
    facts_path = tmp_path / "consumer_facts.jsonl"
    _write_jsonl(
        facts_path,
        [
            _consumer_fact(
                concept="uk_public_sector.value_added_tax_receipts_cash",
                value=204e9,
            ),
            _consumer_fact(
                concept="uk_public_sector.fuel_duty_receipts_cash",
                value=26e9,
            ),
        ],
    )

    target_set = ArchConsumerFactJSONLUKTargetProvider(facts_path).load_target_set(
        TargetQuery(
            period=2025,
            provider_filters={
                "variables": ("vat",),
                "sources": ("obr",),
                "concepts": ("uk_public_sector.value_added_tax_receipts_cash",),
            },
        )
    )

    assert [target.name for target in target_set.targets] == ["obr/vat"]
