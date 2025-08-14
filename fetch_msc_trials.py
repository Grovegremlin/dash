#!/usr/bin/env python3
"""
fetch_msc_trials.py

Fetches ClinicalTrials.gov studies for mesenchymal stem cells using pytrials,
saves raw data as CSV, and reports the number of records retrieved.
"""

import pandas as pd
from pytrials.client import ClinicalTrials
import json
import ast
import re
import os
import numpy as np
import requests
import time
from pathlib import Path
from datetime import datetime
import csv


def fetch_msc_trials_full_v2(
    search_expr: str = "mesenchymal stem cells",
    total_to_fetch: int = 1000,                  # how many you ultimately want
    page_size: int = 500,                        # up to 1000 per API limits
    output_csv: str = "/workspaces/MSC_data/source_data/msc_trials_full_v2.csv",
    output_json: str = "/workspaces/MSC_data/source_data/msc_trials_full_v2.json"
):
    base_url = "https://clinicaltrials.gov/api/v2/studies"
    all_studies = []

    # initial params
    params = {
        "query.term": search_expr,
        "pageSize": page_size,
        "format": "json"
    }

    while True:
        resp = requests.get(base_url, params=params)
        resp.raise_for_status()
        data = resp.json()

        # extract this page’s studies
        batch = data.get("studies", [])
        if not batch:
            print("No more studies returned; stopping.")
            break

        all_studies.extend(batch)
        print(f" → fetched {len(batch)}; total so far: {len(all_studies)}")

        # stop when we have enough
        if len(all_studies) >= total_to_fetch:
            print(f"Reached target of {total_to_fetch} studies.")
            break

        # get token for next page
        token = data.get("nextPageToken")
        if not token:
            print("No nextPageToken; reached last page.")
            break

        # set up for next request
        params["pageToken"] = token

    # trim any excess
    all_studies = all_studies[:total_to_fetch]

    # write one well-formed JSON object, matching the other function's output
    output_data = {"studies": all_studies}
    with open(output_json, "w") as f:
        json.dump(output_data, f, indent=2)
    print(f"Wrote {len(all_studies)} records to {output_json}")

    # flatten and save CSV
    df = pd.json_normalize(all_studies, sep="_")
    df.to_csv(output_csv, index=False)
    print(f"Wrote CSV: {output_csv}")



BASE_TERMS = [
    '"mesenchymal stem cells"', '"mesenchymal stromal cells"',
    '"mesenchymal precursor cells"', '"mpcs"',
    '"hematopoietic stem cell"', '"cd34+"',
    '"adipose-derived stem cells"', '"stromal vascular fraction"',
    '"umbilical cord mesenchymal"', '"cord blood stem cell"',
    '"placental-derived stem cell"', '"amniotic membrane stem"',
    '"neural stem cell"', '"induced pluripotent stem cell"',
    '"embryonic stem cell"'
]

ANCHOR_NCTS = {
    # Add key anchor trials you expect to see; helps with coverage validation
    "rexlemestrocel-l": ["NCT02032004", "NCT01781390"],  # DREAM-HF, post-MI
}

API_BASE = "https://clinicaltrials.gov/api/v2/studies"


def fetch_trials_multi_v3(
    base_terms=BASE_TERMS,
    page_size=500,
    max_per_term=None,
    sleep_seconds=0.2,
    resume_checkpoint_path=None,
    output_json="/workspaces/MSC_data/source_data/stem_cell_trials.json",
    output_csv="/workspaces/MSC_data/source_data/stem_cell_trials.csv",
    term_report_csv="/workspaces/MSC_data/source_data/stem_cell_terms_report.csv",
    enrich_acronyms=False
):
    """
    Multi-pass retrieval across synonym terms with de-duplication & provenance.
    """

    seen = {}          # nct_id -> full study JSON (first occurrence)
    provenance = {}    # nct_id -> set(term strings)
    term_stats = []    # per-term yield metrics
    used_terms = list(base_terms)

    # Optional resume: load existing data & skip already-seen NCT IDs
    if resume_checkpoint_path and os.path.exists(resume_checkpoint_path):
        with open(resume_checkpoint_path) as f:
            prior = json.load(f)
        for study in prior.get("studies", []):
            nct = study["protocolSection"]["identificationModule"]["nctId"]
            seen[nct] = study
            provenance[nct] = set(study.get("_matchTerms", []))
        print(f"[resume] Loaded {len(seen)} prior studies from checkpoint.")

    # Regex for dynamic acronym enrichment (optional)
    ACRONYM_RE = re.compile(r'\b([A-Z][A-Z0-9-]{2,15})\b')

    for term in used_terms[:]:  # copy for safe iteration if we append
        fetched_for_term = 0
        new_ncts_this_term = 0
        page = 1
        params = {"query.term": term, "pageSize": page_size, "format": "json"}

        print(f"\n=== Term: {term} ===")
        while True:
            r = requests.get(API_BASE, params=params, timeout=60)
            r.raise_for_status()
            data = r.json()
            studies = data.get("studies", [])
            if not studies:
                break

            for s in studies:
                id_mod = s.get("protocolSection", {}).get("identificationModule", {})
                nct = id_mod.get("nctId")
                if not nct:
                    continue
                if nct not in seen:
                    seen[nct] = s
                    provenance.setdefault(nct, set()).add(term)
                    new_ncts_this_term += 1
                else:
                    provenance[nct].add(term)

                # Dynamic enrichment: capture new acronyms if desired
                if enrich_acronyms:
                    titles = " ".join([
                        id_mod.get("briefTitle", ""),
                        s.get("protocolSection", {}).get("descriptionModule", {}).get("briefSummary", "")
                    ])
                    for ac in ACRONYM_RE.findall(titles):
                        ac_l = ac.lower()
                        # Heuristic filters: must contain hf, msc, mpc, cell
                        if any(key in ac_l for key in ("hf", "msc", "mpc", "cell")):
                            candidate = f'"{ac_l}"'
                            if candidate not in used_terms and len(candidate) > 3:
                                print(f"  [+] Enrich term discovered: {candidate}")
                                used_terms.append(candidate)

            fetched_for_term += len(studies)

            # optional cap
            if max_per_term and fetched_for_term >= max_per_term:
                print(f"  (hit max_per_term: {max_per_term})")
                break

            token = data.get("nextPageToken")
            if not token:
                break
            params["pageToken"] = token
            page += 1
            if sleep_seconds:
                time.sleep(sleep_seconds)

        term_stats.append({
            "term": term,
            "fetched_total_pagesize_sum": fetched_for_term,
            "new_unique_ncts": new_ncts_this_term,
            "cumulative_unique_ncts": len(seen),
            "yield_ratio": (new_ncts_this_term / fetched_for_term) if fetched_for_term else 0.0
        })
        print(f"Term summary: fetched={fetched_for_term}, new={new_ncts_this_term}, cumulative={len(seen)}")

        # Periodic checkpoint
        if resume_checkpoint_path:
            save_current(seen, provenance, resume_checkpoint_path)

    # Attach provenance & deterministic ordering
    studies_list = []
    for nct, s in seen.items():
        terms_sorted = sorted(provenance.get(nct, []))
        s["_matchTerms"] = terms_sorted
        studies_list.append(s)
    studies_list.sort(key=lambda x: x["protocolSection"]["identificationModule"]["nctId"])

    # Write outputs
    output_data = {
        "retrievedAt": datetime.utcnow().isoformat() + "Z",
        "termsUsed": sorted(set(used_terms)),
        "studies": studies_list,
        "counts": {
            "uniqueNCTs": len(studies_list),
            "terms": len(used_terms)
        }
    }

    with open(output_json, "w") as f:
        json.dump(output_data, f, indent=2)
    print(f"[write] JSON: {output_json} ({len(studies_list)} studies)")

    # Flatten for CSV
    df = pd.json_normalize(studies_list, sep="_")
    df["_matchTerms"] = df["_matchTerms"].apply(lambda x: ";".join(x))
    df.to_csv(output_csv, index=False)
    print(f"[write] CSV:  {output_csv}")

    # Term report CSV
    with open(term_report_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=term_stats[0].keys())
        writer.writeheader()
        writer.writerows(term_stats)
    print(f"[write] Term report: {term_report_csv}")

    # Coverage assertion
    missing = []
    for key, anchor_ids in ANCHOR_NCTS.items():
        for anchor in anchor_ids:
            if anchor not in seen:
                missing.append(anchor)
    if missing:
        print(f"[WARN] Missing expected anchor trials: {missing}")
    else:
        print("[OK] All anchor trials present.")

    return output_data, df, term_stats


def save_current(seen_dict, provenance_dict, path):
    studies_list = []
    for nct, s in seen_dict.items():
        s["_matchTerms"] = sorted(provenance_dict.get(nct, []))
        studies_list.append(s)
    with open(path, "w") as f:
        json.dump({"studies": studies_list}, f, indent=2)
    print(f"[checkpoint] Saved {len(studies_list)} studies to {path}")


def load_and_parse_trials(csv_file: str):
    df = pd.read_csv(csv_file)

    date_cols = [
        "StartDate",
        "PrimaryCompletionDate",
        "CompletionDate",
        "StudyFirstPostDate",
        "ResultsFirstSubmitDate",
        "LastUpdatePostDate"
    ]

    for col in date_cols:
        # coerce errors→NaT so you can count malformed dates
        df[col] = pd.to_datetime(df[col], errors="coerce")

def load_and_parse_trials_json(json_file: str):
    with open(json_file, "r") as f:
        raw_json = json.load(f)
    df = pd.json_normalize(raw_json["studies"])
    return df

def fix_list_dict_columns(df, columns):
    """
    Convert stringified lists/dicts in specified columns back to Python objects.
    """
    for col in columns:
        df[col] = df[col].apply(lambda x: ast.literal_eval(x) if pd.notnull(x) else x)
    return df

def view_shape(csv_file: str):
    raw = pd.read_csv(csv_file)
    print(f"Shape: {raw.shape}")
    print("\nColumn names:")
    print(list(raw.columns))
    print("\nFirst 3 rows (transposed):")
    print(raw.head(3).T)
    print("\nColumns with all missing values:")
    empty_cols = raw.columns[raw.isnull().all()].tolist()
    print(empty_cols)
    print("\nData types:")
    print(raw.dtypes)
    print("\nInfo:")
    raw.info()

def view_shape_json(json_file: str):
    with open(json_file, "r") as f:
        raw_json = json.load(f)
    df = pd.json_normalize(raw_json["studies"])
    print(f"Shape: {df.shape}")
    print("\nColumn names:")
    print(list(df.columns))
    print("\nFirst 3 rows (transposed):")
    print(df.head(3).T)
    print("\nColumns with all missing values:")
    empty_cols = df.columns[df.isnull().all()].tolist()
    print(empty_cols)
    print("\nData types:")
    print(df.dtypes)
    print("\nInfo:")
    df.info()

def view_clean_json(json_file: str):
    with open(json_file, "r") as f:
        data = json.load(f)
    # If the file is a list of records, use as is; if dict, try to find the main list
    if isinstance(data, dict):
        # Try to find the first list in the dict
        for v in data.values():
            if isinstance(v, list):
                records = v
                break
        else:
            raise ValueError("No list of records found in JSON.")
    elif isinstance(data, list):
        records = data
    else:
        raise ValueError("Unrecognized JSON structure.")
    df = pd.DataFrame(records)
    print(f"Shape: {df.shape}")
    print("\nColumn names:")
    print(list(df.columns))
    print("\nFirst 3 rows (transposed):")
    print(df.head(3).T)
    print("\nColumns with all missing values:")
    empty_cols = df.columns[df.isnull().all()].tolist()
    print(empty_cols)
    print("\nData types:")
    print(df.dtypes)
    print("\nInfo:")
    df.info()

def print_trial_options():
    ct = ClinicalTrials()
    print(ct.study_fields)


def clean_and_normalize_trials_v2(raw_json_file: str, output_dir: str = "cleaned_data_v2"):
    """
    Processes raw JSON from ClinicalTrials.gov into structured, analysis-ready
    DataFrames, handling nested data, type conversion, and cleaning.
    This version is adapted to handle the full data structure from the v2 API.
    """
    import itertools
    with open(raw_json_file, "r") as f:
        data = json.load(f)
    studies_data = data.get("studies", [])
    if not studies_data:
        return {}

    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # --- Main Studies Table ---
    studies_rows = []
    for s in studies_data:
        protocol = s.get("protocolSection", {})
        ident = protocol.get("identificationModule", {})
        status = protocol.get("statusModule", {})
        design = protocol.get("designModule", {})
        sponsor = protocol.get("sponsorCollaboratorsModule", {})
        eligibility = protocol.get("eligibilityModule", {})
        oversight = protocol.get("oversightModule", {})
        locations_module = protocol.get("contactsLocationsModule", {})

        # Extract and parse locations
        locations = locations_module.get("locations", [])
        countries = []
        if locations:
            countries = [loc.get("country").split(",")[0] for loc in locations if loc.get("country")]
        unique_countries = sorted(list(set(countries)))

        # Check for FDA oversight
        is_fda_drug = oversight.get("isFdaRegulatedDrug", False)
        is_fda_device = oversight.get("isFdaRegulatedDevice", False)
        fda_oversight = is_fda_drug or is_fda_device

        # Extract intervention names for EXPERIMENTAL arms
        experimental_intervention_names = []
        arms_module = protocol.get("armsInterventionsModule", {})
        if arms_module:
            arm_groups = arms_module.get("armGroups", [])
            for arm_group in arm_groups:
                if arm_group.get("type") == "EXPERIMENTAL":
                    intervention_names = arm_group.get("interventionNames", [])
                    for intervention_name in intervention_names:
                        # Parse to get only the part after ":"
                        if ":" in intervention_name:
                            parsed_name = intervention_name.split(":", 1)[1].strip()
                            experimental_intervention_names.append(parsed_name)
                        else:
                            experimental_intervention_names.append(intervention_name)
        
        studies_rows.append({
            "nctId": ident.get("nctId"),
            "briefTitle": ident.get("briefTitle"),
            "officialTitle": ident.get("officialTitle"),
            "orgStudyId": ident.get("orgStudyIdInfo", {}).get("id"),
            "organizationFullName": ident.get("organization", {}).get("fullName"),
            "organizationClass": ident.get("organization", {}).get("class"),
            "overallStatus": status.get("overallStatus"),
            "startDate": status.get("startDateStruct", {}).get("date"),
            "primaryCompletionDate": status.get("primaryCompletionDateStruct", {}).get("date"),
            "completionDate": status.get("completionDateStruct", {}).get("date"),
            "studyType": design.get("studyType"),
            "phases": ", ".join(design.get("phases", [])) if design.get("phases") else None,
            "enrollmentCount": design.get("enrollmentInfo", {}).get("count"),
            "leadSponsorName": sponsor.get("leadSponsor", {}).get("name"),
            "responsiblePartyType": sponsor.get("responsibleParty", {}).get("type"),
            "healthyVolunteers": eligibility.get("healthyVolunteers"),
            "sex": eligibility.get("sex"),
            "minimumAge": eligibility.get("minimumAge"),
            "stdAges": ", ".join(eligibility.get("stdAges", [])) if eligibility.get("stdAges") else None,
            "hasResults": s.get("hasResults"),
            "referencesModule": protocol.get("referencesModule"), # embed full module
            "FDAOVERSIGHT": fda_oversight,
            "LOCATIONS": unique_countries,
            "experimentalInterventionNames": experimental_intervention_names if experimental_intervention_names else None
        })
    studies_df = pd.DataFrame(studies_rows)

    # --- Conditions Table ---
    conditions_rows = []
    for s in studies_data:
        nct = s["protocolSection"]["identificationModule"]["nctId"]
        conditions = s["protocolSection"]["conditionsModule"].get("conditions", [])
        for cond in conditions:
            conditions_rows.append({"nctId": nct, "condition": cond})
    conditions_df = pd.DataFrame(conditions_rows)

    # --- Interventions by Arm Table ---
    interventions_by_arm_rows = []
    for s in studies_data:
        protocol = s.get("protocolSection", {})
        if not protocol:
            continue
        
        ident_module = protocol.get("identificationModule", {})
        nct = ident_module.get("nctId")
        
        arms_module = protocol.get("armsInterventionsModule", {})
        if not arms_module:
            continue
            
        arms = arms_module.get("armGroups", [])
        interventions = arms_module.get("interventions", [])
        
        if not nct or not arms or not interventions:
            continue

        # map intervention descriptions by arm label
        prod_by_arm = {i["armGroupLabels"][0]: i for i in interventions if i.get("armGroupLabels")}
        
        for arm in arms:
            prod = prod_by_arm.get(arm.get("label"), {})
            interventions_by_arm_rows.append({
                "nctId": nct,
                "arm_label": arm.get("label"),
                "arm_type": arm.get("type"),
                "product_name": prod.get("name"),
                "product_category": prod.get("type"),
                "administration_details": arm.get("description", "").replace("\r\n", " ")
            })
    interventions_by_arm_df = pd.DataFrame(interventions_by_arm_rows)


    all_dfs = {
        "studies": studies_df,
        "conditions": conditions_df,
        "interventions_by_arm": interventions_by_arm_df,
    }

    # --- Clean and save each table ---
    for name, df in all_dfs.items():
        output_path = os.path.join(output_dir, f"{name}.csv")
        df.to_csv(output_path, index=False)
        print(f"Saved {name} data to {output_path}")

    # --- Also save as JSON ---
    for name, df in all_dfs.items():
        output_path = os.path.join(output_dir, f"{name}.json")
        df.to_json(output_path, orient='records', indent=2)
        print(f"Saved {name} data to {output_path}")

    return all_dfs


if __name__ == "__main__":
    # To run, uncomment the desired function call
    # fetch_msc_trials(max_studies=1000)
    # view_shape("msc_trials_raw.csv")
    # view_shape_json("source_data/msc_trials_raw.json")
    # view_clean_json("cleaned_data/studies.json")
    # print_trial_options()
    #fetch_msc_trials_full_v2()
    #fetch_trials_multi_v3()



    # --- Option 1: Fetch full data (max 100) ---
    #fetch_msc_trials_full(
    #     search_expr="mesenchymal stem cells",
    #     max_studies=100,
    #     output_csv="/workspaces/MSC_data/source_data/msc_trials_raw_full.csv",
    #     output_json="/workspaces/MSC_data/source_data/msc_trials_raw_full.json"
    #)

    # --- Option 2: Clean and normalize the full data ---
    all_cleaned_data_v2 = clean_and_normalize_trials_v2(
        raw_json_file="/workspaces/MSC_data/source_data/stem_cell_trials.json",
        output_dir="cleaned_data_v4"
    )
    # Example of how to save the cleaned data (can be adapted)
    if all_cleaned_data_v2:
        print("All data cleaned and saved successfully.")