#!/usr/bin/env python3
"""
OPML to YAML converter for Phase 16 URL Collection Module

Converts ChainFeeds RAW.opml into structured YAML configuration files:
- categories.yaml: RSS source categories with enabled control
- rss-sources.yaml: Individual RSS sources with metadata

Supports incremental updates: preserves existing IDs and enabled states.
"""

import argparse
import xml.etree.ElementTree as ET
import yaml
from pathlib import Path
from typing import Dict, List, Optional
import sys


def parse_opml(opml_path: str) -> tuple[List[Dict], List[Dict]]:
    """
    Parse OPML file and extract categories and sources.

    Returns:
        tuple: (categories, sources) lists
    """
    try:
        tree = ET.parse(opml_path)
        root = tree.getroot()
    except ET.ParseError as e:
        print(f"Error parsing OPML file: {e}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print(f"OPML file not found: {opml_path}", file=sys.stderr)
        sys.exit(1)

    body = root.find('.//body')
    if body is None:
        print("No body element found in OPML", file=sys.stderr)
        sys.exit(1)

    categories = []
    sources = []
    category_id = 1
    source_id = 1

    # Process each top-level category
    for category_outline in body.findall('./outline'):
        category_text = category_outline.get('text', '').strip()
        category_title = category_outline.get('title', category_text).strip()

        if not category_text:
            print(f"Warning: Skipping category with empty text", file=sys.stderr)
            continue

        # Add category
        category = {
            'id': category_id,
            'name': category_title,
            'enabled': True
        }
        categories.append(category)
        print(f"Found category {category_id}: {category_title}")

        # Process sources within this category
        source_count = 0
        for source_outline in category_outline.findall('./outline'):
            # Only process RSS sources (with xmlUrl)
            xml_url = source_outline.get('xmlUrl', '').strip()
            if not xml_url:
                continue

            source_title = source_outline.get('title', '').strip()
            source_text = source_outline.get('text', source_title).strip()
            html_url = source_outline.get('htmlUrl', '').strip()

            if not source_title and not source_text:
                print(f"Warning: Skipping source with empty title in category {category_id}", file=sys.stderr)
                continue

            # Use title if available, otherwise use text
            final_title = source_title if source_title else source_text

            source = {
                'id': source_id,
                'title': final_title,
                'xml_url': xml_url,
                'html_url': html_url if html_url else None,
                'category_id': category_id,
                'enabled': True
            }
            sources.append(source)
            source_id += 1
            source_count += 1

        print(f"  Found {source_count} sources in category: {category_title}")
        category_id += 1

    print(f"\nSummary: {len(categories)} categories, {len(sources)} sources")
    return categories, sources


def load_existing_yaml(file_path: str) -> Dict:
    """Load existing YAML file if it exists."""
    path = Path(file_path)
    if path.exists():
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except yaml.YAMLError as e:
            print(f"Warning: Error parsing existing YAML {file_path}: {e}", file=sys.stderr)
            return {}
    return {}


def merge_categories(new_categories: List[Dict], existing_data: Dict) -> Dict:
    """
    Merge new categories with existing ones, preserving IDs and enabled states.
    Fixed: Proper ID collision detection with unified int/str handling.
    """
    existing_categories = existing_data.get('categories', {})
    merged_categories = {}

    # Collect all used IDs (handle both int and str keys from YAML)
    used_ids = set()
    existing_by_name = {}

    for cat_id, cat_data in existing_categories.items():
        if isinstance(cat_data, dict) and 'name' in cat_data:
            # Convert to int for consistent ID management
            numeric_id = int(cat_id) if isinstance(cat_id, str) else cat_id
            used_ids.add(numeric_id)
            existing_by_name[cat_data['name']] = (numeric_id, cat_data)

    # Process new categories
    for new_cat in new_categories:
        name = new_cat['name']

        if name in existing_by_name:
            # Category exists, preserve ID and enabled state
            existing_id, existing_data = existing_by_name[name]
            merged_categories[existing_id] = {
                'name': name,
                'enabled': existing_data.get('enabled', True)
            }
            print(f"Preserved category {existing_id}: {name} (enabled: {existing_data.get('enabled', True)})")
        else:
            # New category, find next available ID
            cat_id = new_cat['id']

            # Fixed: Check against numeric used_ids set, not string keys
            while cat_id in used_ids:
                cat_id += 1

            # Record the new ID as used
            used_ids.add(cat_id)
            merged_categories[cat_id] = {
                'name': name,
                'enabled': True
            }
            print(f"Added new category {cat_id}: {name}")

    return {'categories': merged_categories}


def merge_sources(new_sources: List[Dict], existing_data: Dict) -> Dict:
    """
    Merge new sources with existing ones, preserving IDs and enabled states.
    Fixed: Unified int/str ID handling to prevent type-related bugs.
    """
    existing_sources = existing_data.get('sources', [])

    # Create lookup by xml_url for existing sources
    existing_by_url = {}
    for existing_source in existing_sources:
        if isinstance(existing_source, dict) and 'xml_url' in existing_source:
            existing_by_url[existing_source['xml_url']] = existing_source

    # Track used IDs (convert all to int for consistency)
    used_ids = set()
    for existing_source in existing_sources:
        if isinstance(existing_source, dict) and 'id' in existing_source:
            # Fixed: Convert to int to handle both int and str IDs from YAML
            source_id = existing_source['id']
            numeric_id = int(source_id) if isinstance(source_id, str) else source_id
            used_ids.add(numeric_id)

    merged_sources = []
    next_id = max(used_ids) + 1 if used_ids else 1

    # Process new sources
    for new_source in new_sources:
        xml_url = new_source['xml_url']

        if xml_url in existing_by_url:
            # Source exists, preserve ID and enabled state
            existing = existing_by_url[xml_url]
            # Ensure ID is int for consistency
            existing_id = existing['id']
            numeric_id = int(existing_id) if isinstance(existing_id, str) else existing_id

            merged_source = {
                'id': numeric_id,
                'title': new_source['title'],  # Update title from OPML
                'xml_url': xml_url,
                'html_url': new_source.get('html_url'),
                'category_id': new_source['category_id'],  # Update category mapping
                'enabled': existing.get('enabled', True)
            }
            merged_sources.append(merged_source)
            print(f"Updated source {numeric_id}: {new_source['title']}")
        else:
            # New source - find next available ID
            while next_id in used_ids:
                next_id += 1

            merged_source = {
                'id': next_id,
                'title': new_source['title'],
                'xml_url': xml_url,
                'html_url': new_source.get('html_url'),
                'category_id': new_source['category_id'],
                'enabled': True
            }
            merged_sources.append(merged_source)
            used_ids.add(next_id)
            print(f"Added new source {next_id}: {new_source['title']}")
            next_id += 1

    return {'sources': merged_sources}


def save_yaml(data: Dict, file_path: str) -> None:
    """Save data to YAML file with proper formatting."""
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with open(path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
        print(f"Saved: {file_path}")
    except Exception as e:
        print(f"Error saving {file_path}: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description='Convert ChainFeeds OPML to YAML configuration files'
    )
    parser.add_argument(
        '--input',
        required=True,
        help='Path to input OPML file'
    )
    parser.add_argument(
        '--outdir',
        default='.',
        help='Output directory for YAML files (default: current directory)'
    )
    parser.add_argument(
        '--categories-file',
        default='categories.yaml',
        help='Output filename for categories (default: categories.yaml)'
    )
    parser.add_argument(
        '--sources-file',
        default='rss-sources.yaml',
        help='Output filename for sources (default: rss-sources.yaml)'
    )

    args = parser.parse_args()

    print(f"Parsing OPML file: {args.input}")
    categories, sources = parse_opml(args.input)

    # Prepare output paths
    outdir = Path(args.outdir)
    categories_path = outdir / args.categories_file
    sources_path = outdir / args.sources_file

    # Load existing files
    print(f"\nChecking for existing configuration files...")
    existing_categories = load_existing_yaml(str(categories_path))
    existing_sources = load_existing_yaml(str(sources_path))

    # Merge with existing data
    print(f"\nMerging categories...")
    merged_categories = merge_categories(categories, existing_categories)

    print(f"\nMerging sources...")
    merged_sources = merge_sources(sources, existing_sources)

    # Save results
    print(f"\nSaving configuration files...")
    save_yaml(merged_categories, str(categories_path))
    save_yaml(merged_sources, str(sources_path))

    print(f"\nComplete! Generated:")
    print(f"  - {categories_path} ({len(merged_categories['categories'])} categories)")
    print(f"  - {sources_path} ({len(merged_sources['sources'])} sources)")


if __name__ == '__main__':
    main()