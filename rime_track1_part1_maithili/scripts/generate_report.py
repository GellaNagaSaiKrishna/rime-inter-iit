#!/usr/bin/env python3
"""
Generate diagnostic and evaluation Markdown reports.
"""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Generate diagnostic report")
    parser.add_argument("--input_json", type=str, required=True)
    parser.add_argument("--output_md", type=str, required=True)
    args = parser.parse_args()

    with open(args.input_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    md_content = f"# Part 1 Evaluation & Audit Report\n\n```json\n{json.dumps(data, indent=2)}\n```\n"
    with open(args.output_md, "w", encoding="utf-8") as f:
        f.write(md_content)

    print(f"Report written to: {args.output_md}")


if __name__ == "__main__":
    main()
