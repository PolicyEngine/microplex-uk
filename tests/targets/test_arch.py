from __future__ import annotations

import json
from pathlib import Path

from microplex.core import EntityType
from microplex.targets import FilterOperator, TargetAggregation, TargetQuery

from microplex_uk.targets import ArchConsumerFactJSONLUKTargetProvider


def _consumer_fact(
    *,
    concept: str,
    value: float,
    geography_id: str = "GBR",
    geography_level: str = "country",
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
        "geography": {"id": geography_id, "level": geography_level, "name": geography_id},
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
        TargetQuery(period=2025)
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
        TargetQuery(period=2024)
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
