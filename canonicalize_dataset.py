#!/usr/bin/env python3
"""
Canonicalize the entire MSC dataset and save to a new file.

This script:
1. Loads the full dataset from studies_with_cellularity.json
2. Applies source canonicalization and donor attribute extraction
3. Creates an exploded dataset (one row per canonical source)
4. Saves the canonicalized dataset to a new JSON file
5. Generates summary statistics
"""

import json
import pandas as pd
from datetime import datetime
from data_loader import load_studies_data, load_conditions_data, preprocess_data
from source_canonicalization import canonicalise_and_explode_sources, generate_canonical_source_distribution


def canonicalize_full_dataset(
    input_file: str = "/workspaces/MSC_data/cleaned_data_v4/studies_with_cellularity.json",
    output_file: str = "/workspaces/MSC_data/cleaned_data_v4/studies_canonicalized.json",
    summary_file: str = "/workspaces/MSC_data/cleaned_data_v4/canonicalization_summary.json"
):
    """
    Canonicalize the entire dataset and save results.
    
    Args:
        input_file: Path to input JSON file
        output_file: Path to save canonicalized data
        summary_file: Path to save summary statistics
    """
    
    print("=" * 60)
    print("MSC Dataset Source Canonicalization")
    print("=" * 60)
    
    # Load and preprocess data
    print("\n1. Loading and preprocessing data...")
    df = load_studies_data()
    conditions_dict = load_conditions_data()
    df = preprocess_data(df, conditions_dict)
    
    print(f"   ✓ Loaded {len(df)} total studies")
    
    # Check if msc_source_category column exists
    if 'msc_source_category' not in df.columns:
        print(f"   ✗ ERROR: 'msc_source_category' column not found in dataset")
        print(f"   Available columns: {list(df.columns)}")
        return
    
    # Count studies with source information
    has_source = df['msc_source_category'].notna() & (df['msc_source_category'] != '')
    studies_with_source = has_source.sum()
    print(f"   ✓ {studies_with_source} studies have source category information")
    
    # Apply canonicalization to the entire dataset
    print("\n2. Applying source canonicalization...")
    df_canonical = canonicalise_and_explode_sources(df, 'msc_source_category')
    
    print(f"   ✓ Original dataset: {len(df)} studies")
    print(f"   ✓ Canonicalized dataset: {len(df_canonical)} rows (exploded by source)")
    
    # Calculate explosion factor
    explosion_factor = len(df_canonical) / len(df) if len(df) > 0 else 0
    print(f"   ✓ Explosion factor: {explosion_factor:.2f}x (some studies have multiple sources)")
    
    # Generate summary statistics
    print("\n3. Generating summary statistics...")
    
    # Overall source distribution
    total_studies = len(df)
    source_dist = generate_canonical_source_distribution(df_canonical, total_studies)
    
    # Donor attribute frequencies
    donor_cols = [col for col in df_canonical.columns if col.startswith('donor_')]
    donor_summary = {}
    for col in donor_cols:
        count = df_canonical[col].sum()
        percentage = (count / total_studies * 100)
        donor_summary[col.replace('donor_', '')] = {
            'count': int(count),
            'percentage': round(percentage, 2)
        }
    
    # Count unique studies per canonical source
    unique_studies_per_source = df_canonical.groupby('canonical_source')['nctId'].nunique().reset_index()
    unique_studies_per_source.columns = ['canonical_source', 'unique_studies']
    
    # Merge with total counts
    source_dist_detailed = source_dist.merge(unique_studies_per_source, on='canonical_source', how='left')
    
    print(f"   ✓ Found {len(source_dist)} canonical source categories")
    print(f"   ✓ Found {len(donor_summary)} donor attribute types")
    
    # Save canonicalized dataset
    print("\n4. Saving canonicalized dataset...")
    
    # Convert DataFrame to records format for JSON serialization
    records = df_canonical.to_dict('records')
    
    import numpy as np
    # Handle datetime serialization and skip pd.isna for lists/arrays/dicts
    for record in records:
        for key, value in record.items():
            if isinstance(value, (list, dict, np.ndarray)):
                continue  # leave as is
            elif pd.isna(value):
                record[key] = None
            elif isinstance(value, pd.Timestamp):
                record[key] = value.isoformat() if not pd.isna(value) else None
    
    # Save the canonicalized data
    with open(output_file, 'w') as f:
        json.dump(records, f, indent=2, default=str)
    
    print(f"   ✓ Saved canonicalized dataset to: {output_file}")
    
    # Create comprehensive summary
    summary = {
        'metadata': {
            'created_at': datetime.now().isoformat(),
            'input_file': input_file,
            'output_file': output_file,
            'total_original_studies': len(df),
            'total_canonicalized_rows': len(df_canonical),
            'studies_with_source_info': int(studies_with_source),
            'explosion_factor': round(explosion_factor, 3)
        },
        'canonical_sources': {
            'distribution': source_dist_detailed.to_dict('records'),
            'summary': {
                'total_categories': len(source_dist),
                'most_common': source_dist.iloc[0]['canonical_source'] if len(source_dist) > 0 else None,
                'most_common_count': int(source_dist.iloc[0]['count']) if len(source_dist) > 0 else 0
            }
        },
        'donor_attributes': {
            'frequencies': donor_summary,
            'summary': {
                'total_attributes': len(donor_summary),
                'most_common': max(donor_summary.keys(), key=lambda x: donor_summary[x]['count']) if donor_summary else None
            }
        }
    }
    
    # Save summary statistics
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"   ✓ Saved summary statistics to: {summary_file}")
    
    # Display summary
    print("\n5. Summary Statistics")
    print("-" * 40)
    
    print(f"\nDataset Overview:")
    print(f"  • Original studies: {len(df):,}")
    print(f"  • Studies with source info: {studies_with_source:,}")
    print(f"  • Canonicalized rows: {len(df_canonical):,}")
    print(f"  • Explosion factor: {explosion_factor:.2f}x")
    
    print(f"\nTop 10 Canonical Sources:")
    for i, row in source_dist.head(10).iterrows():
        print(f"  • {row['canonical_source']}: {row['count']} ({row['percentage']:.1f}%)")
    
    if donor_summary:
        print(f"\nDonor Attributes:")
        for attr, data in sorted(donor_summary.items(), key=lambda x: x[1]['count'], reverse=True):
            if data['count'] > 0:
                print(f"  • {attr}: {data['count']} ({data['percentage']:.1f}%)")
    
    print(f"\n✓ Canonicalization complete!")
    print(f"✓ Files saved:")
    print(f"  - Canonicalized data: {output_file}")
    print(f"  - Summary statistics: {summary_file}")


if __name__ == "__main__":
    # Run the canonicalization
    canonicalize_full_dataset()
