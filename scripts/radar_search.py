#!/usr/bin/env python3
"""
Code Radar - Search indexed projects
Usage: python radar_search.py <project_keyword> <search_query>
"""
import json
import os
import sys
from pathlib import Path
from difflib import SequenceMatcher

WORKSPACE = Path(r"C:\Users\Administrator\.openclaw\workspace")
CODE_INDEXES = WORKSPACE / "code_indexes"

def list_indexed_projects():
    """List all indexed projects"""
    if not CODE_INDEXES.exists():
        return []
    return [d.name for d in CODE_INDEXES.iterdir() if d.is_dir()]

def fuzzy_match(keyword: str, projects: list) -> str:
    """Fuzzy match project name"""
    keyword_lower = keyword.lower()
    matches = []
    
    for proj in projects:
        proj_lower = proj.lower()
        # Complete match
        if keyword_lower in proj_lower or proj_lower in keyword_lower:
            matches.append((proj, len(proj)))  # Prefer shortest match
        # Partial match
        elif any(c in proj_lower for c in keyword_lower.split()):
            # Calculate similarity
            ratio = SequenceMatcher(None, keyword_lower, proj_lower).ratio()
            matches.append((proj, -ratio))  # Negative so higher ratio sorts first
    
    if not matches:
        return None
    
    # Sort: prefer shortest, then highest similarity
    # Sort by length first, then by similarity ratio
    def sort_key(x):
        ratio = SequenceMatcher(None, keyword.lower(), x[0].lower()).ratio()
        return (x[1], -ratio)
    matches.sort(key=sort_key)
    return matches[0][0]

def search_index(project_name: str, query: str):
    """Search the index"""
    index_dir = CODE_INDEXES / project_name
    index_file = index_dir / "full_index.json"
    
    if not index_file.exists():
        return None, f"Index not found: {project_name}"
    
    with open(index_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    query_lower = query.lower()
    query_words = query_lower.split()
    
    results = {
        "functions": [],
        "apis": [],
        "files": [],
        "errors": []
    }
    
    # Search functions
    for func in data.get('functions', []):
        name_lower = func['name'].lower()
        file_lower = func['file'].lower()
        
        # Exact match
        if query_lower in name_lower or query_lower in file_lower:
            results["functions"].append(func)
            continue
        
        # Word match
        if any(w in name_lower or w in file_lower for w in query_words):
            results["functions"].append(func)
    
    # Search APIs
    for api in data.get('apis', []):
        endpoint_lower = api['endpoint'].lower()
        file_lower = api['file'].lower()
        
        if query_lower in endpoint_lower or query_lower in file_lower:
            results["apis"].append(api)
        elif any(w in endpoint_lower or w in file_lower for w in query_words):
            results["apis"].append(api)
    
    # Search errors
    for err in data.get('errors', []):
        code_lower = err['code'].lower()
        file_lower = err['file'].lower()
        
        if query_lower in code_lower or query_lower in file_lower:
            results["errors"].append(err)
        elif any(w in code_lower or w in file_lower for w in query_words):
            results["errors"].append(err)
    
    return data, results

def format_results(project: str, data: dict, results: dict, query: str) -> str:
    """Format output results"""
    output = []
    output.append(f"[RESULT] Code Radar - Precise Location")
    output.append(f"=" * 50)
    output.append(f"**Project**: {project}")
    output.append(f"**Query**: {query}")
    output.append(f"")
    
    # Function results
    if results["functions"]:
        output.append(f"## [FUNC] Functions ({len(results['functions'])} found)")
        output.append(f"")
        # Group by file
        by_file = {}
        for f in results["functions"]:
            fp = f['file']
            if fp not in by_file:
                by_file[fp] = []
            by_file[fp].append(f['name'])
        
        for fp, funcs in sorted(by_file.items(), key=lambda x: x[0]):
            output.append(f"### {fp}")
            for fn in funcs:
                output.append(f"- `{fn}()`")
            output.append("")
    
    # API results
    if results["apis"]:
        output.append(f"## [API] API Endpoints ({len(results['apis'])} found)")
        output.append(f"")
        by_file = {}
        for a in results["apis"]:
            fp = a['file']
            if fp not in by_file:
                by_file[fp] = []
            by_file[fp].append(a['endpoint'])
        
        for fp, endpoints in sorted(by_file.items(), key=lambda x: x[0]):
            output.append(f"### {fp}")
            for ep in endpoints:
                output.append(f"- `{ep}`")
            output.append("")
    
    # Error results
    if results["errors"]:
        output.append(f"## [ERR] Error Codes ({len(results['errors'])} found)")
        output.append(f"")
        by_file = {}
        for e in results["errors"]:
            fp = e['file']
            if fp not in by_file:
                by_file[fp] = []
            by_file[fp].append(e['code'])
        
        for fp, codes in sorted(by_file.items(), key=lambda x: x[0]):
            output.append(f"### {fp}")
            for code in codes:
                output.append(f"- `{code}`")
            output.append("")
    
    # No results
    if not any(results.values()):
        output.append(f"[WARN] No matching results found")
        output.append(f"")
        output.append(f"**Possible reasons**:")
        output.append(f"- Search term not specific enough")
        output.append(f"- Project lacks related code")
        output.append(f"- Need to rescan project")
    
    return "\n".join(output)

def main():
    if len(sys.argv) < 3:
        print("Usage: python radar_search.py <project_keyword> <search_query>")
        print("Example: python radar_search.py sub2api web popup")
        print("")
        print("Indexed projects:")
        for p in list_indexed_projects():
            print(f"  - {p}")
        sys.exit(1)
    
    keyword = sys.argv[1]
    query = sys.argv[2]
    
    # Find project
    projects = list_indexed_projects()
    if not projects:
        print("[ERROR] No indexed projects!")
        print("Please scan a project first:")
        print("  python radar_scan.py <repo_url> [project_name]")
        sys.exit(1)
    
    project = fuzzy_match(keyword, projects)
    if not project:
        print(f"[ERROR] Project not found: {keyword}")
        print(f"Indexed projects: {projects}")
        sys.exit(1)
    
    if project != keyword:
        print(f"[MATCH] '{keyword}' -> '{project}'")
    
    # Search
    data, results_or_error = search_index(project, query)
    
    if data is None:
        print(f"[ERROR] Search failed: {results_or_error}")
        sys.exit(1)
    
    # Output results
    print(format_results(project, data, results_or_error, query))

if __name__ == "__main__":
    main()
