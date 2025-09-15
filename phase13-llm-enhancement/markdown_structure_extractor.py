#!/usr/bin/env python3
"""
Markdown Structure Extractor

This script extracts structural information from Markdown files to enable
efficient content analysis without processing full text content.

Usage:
    python3 markdown_structure_extractor.py [filename]
    python3 markdown_structure_extractor.py  # Process all .md files in current directory
"""

import re
import os
import json
from pathlib import Path


def extract_markdown_structure(file_path):
    """
    Extract structural information from a markdown file.

    Args:
        file_path (str): Path to the markdown file

    Returns:
        dict: Structured information about the markdown content
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        return {'error': f'Failed to read file: {e}'}

    lines = content.split('\n')

    structure = {
        'file_name': os.path.basename(file_path),
        'title': '',
        'headings': [],
        'metadata': [],
        'lists': [],
        'bold_items': [],
        'italic_items': [],
        'links': [],
        'stats': {
            'total_lines': len(lines),
            'total_chars': len(content),
            'non_empty_lines': len([line for line in lines if line.strip()]),
            'heading_count': 0,
            'paragraph_count': 0
        }
    }

    paragraph_count = 0
    in_code_block = False

    for i, line in enumerate(lines):
        stripped_line = line.strip()

        # Track code blocks to avoid false positives
        if stripped_line.startswith('```'):
            in_code_block = not in_code_block
            continue

        # Skip lines inside code blocks
        if in_code_block:
            continue

        # Extract title (first H1 heading)
        if line.startswith('# ') and not structure['title']:
            structure['title'] = line[2:].strip()

        # Extract all headings
        if line.startswith('#'):
            level = len(line) - len(line.lstrip('#'))
            if level <= 6:  # Valid heading levels
                text = line[level:].strip()
                structure['headings'].append({
                    'level': level,
                    'text': text,
                    'line_number': i + 1
                })
                structure['stats']['heading_count'] += 1

        # Extract metadata (italics at the beginning, usually publication info)
        if stripped_line.startswith('*') and i < 10 and not stripped_line.startswith('**'):
            structure['metadata'].append(stripped_line)

        # Extract list items
        if (stripped_line.startswith('- ') or
            stripped_line.startswith('+ ') or
            stripped_line.startswith('* ') or
            stripped_line.startswith('> ') or
            re.match(r'^\d+\. ', stripped_line)):

            # Truncate long list items
            list_text = stripped_line[:100] + '...' if len(stripped_line) > 100 else stripped_line
            structure['lists'].append(list_text)

        # Extract bold text
        bold_matches = re.findall(r'\*\*(.*?)\*\*', line)
        structure['bold_items'].extend(bold_matches)

        # Extract italic text (but not bold-italic)
        italic_matches = re.findall(r'(?<!\*)\*([^*]+?)\*(?!\*)', line)
        structure['italic_items'].extend(italic_matches)

        # Extract links
        link_matches = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', line)
        for link_text, link_url in link_matches:
            structure['links'].append({
                'text': link_text,
                'url': link_url
            })

        # Count paragraphs (non-empty lines that are not headings, lists, or special elements)
        if (stripped_line and
            not stripped_line.startswith('#') and
            not stripped_line.startswith(('-', '+', '*', '>', '```')) and
            not re.match(r'^\d+\. ', stripped_line) and
            not stripped_line.startswith('![') and
            not stripped_line.startswith('*') and
            not stripped_line == '---'):
            paragraph_count += 1

    structure['stats']['paragraph_count'] = paragraph_count

    # Remove duplicates and limit items
    structure['bold_items'] = list(set(structure['bold_items']))[:20]
    structure['italic_items'] = list(set(structure['italic_items']))[:20]
    structure['lists'] = structure['lists'][:20]

    return structure


def analyze_single_file(file_path):
    """Analyze a single markdown file and print results."""
    result = extract_markdown_structure(file_path)

    if 'error' in result:
        print(f"Error processing {file_path}: {result['error']}")
        return

    print(f"\n=== {result['file_name']} ===")
    print(f"Title: {result['title'] or 'No title found'}")
    print(f"Size: {result['stats']['total_chars']} chars, {result['stats']['total_lines']} lines")
    print(f"Structure: {result['stats']['heading_count']} headings, {result['stats']['paragraph_count']} paragraphs")

    if result['headings']:
        print("Headings:")
        for heading in result['headings'][:5]:  # Show first 5 headings
            print(f"  H{heading['level']}: {heading['text']}")
        if len(result['headings']) > 5:
            print(f"  ... and {len(result['headings']) - 5} more")

    if result['bold_items']:
        print(f"Key points ({len(result['bold_items'])} bold items):")
        for item in result['bold_items'][:5]:
            print(f"  **{item}**")
        if len(result['bold_items']) > 5:
            print(f"  ... and {len(result['bold_items']) - 5} more")

    if result['metadata']:
        print("Metadata:")
        for meta in result['metadata']:
            print(f"  {meta}")


def analyze_all_files():
    """Analyze all markdown files in current directory."""
    md_files = list(Path('.').glob('*.md'))

    if not md_files:
        print("No markdown files found in current directory.")
        return

    print(f"Found {len(md_files)} markdown files")

    all_results = []

    for md_file in sorted(md_files):
        result = extract_markdown_structure(md_file)
        all_results.append(result)

        # Print summary for each file
        if 'error' not in result:
            print(f"{result['file_name']}: {result['stats']['heading_count']} headings, "
                  f"{result['stats']['total_chars']} chars")

    # Save summary to JSON
    with open('markdown_analysis_summary.json', 'w', encoding='utf-8') as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)

    print(f"\nDetailed analysis saved to: markdown_analysis_summary.json")
    return all_results


def main():
    """Main function to handle command line usage."""
    import sys

    if len(sys.argv) > 1:
        # Analyze specific file
        file_path = sys.argv[1]
        if not os.path.exists(file_path):
            print(f"File not found: {file_path}")
            return
        analyze_single_file(file_path)
    else:
        # Analyze all markdown files in current directory
        analyze_all_files()


if __name__ == "__main__":
    main()