#!/usr/bin/env python3
"""
Code Radar - Scan and generate project index
Usage: python radar_scan.py <repo_url> [project_name]
"""
import json
import os
import subprocess
import sys
import re
from pathlib import Path
from datetime import datetime
import shutil

WORKSPACE = Path(r"C:\Users\Administrator\.openclaw\workspace")
CODE_INDEXES = WORKSPACE / "code_indexes"
TEMP_DIR = Path.home() / "AppData" / "Local" / "Temp" / "radar_scan"

def ensure_dirs():
    CODE_INDEXES.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

def scan_repository(repo_url: str, project_name: str, output_dir: Path):
    """Use codemap to scan repository"""
    print(f"[CLONE] Repository: {repo_url}")
    
    # Clone to temp directory
    clone_dir = TEMP_DIR / f"clone_{project_name}"
    if clone_dir.exists():
        shutil.rmtree(clone_dir)
    
    try:
        subprocess.run([
            "git", "clone", "--depth", "1", 
            repo_url, str(clone_dir)
        ], check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Clone failed: {e.stderr}")
        raise RuntimeError(f"Cannot clone repository: {repo_url}")

    print(f"[OK] Clone success, scanning...")
    
    # Scan files
    all_files = []
    for file_path in clone_dir.rglob("*"):
        if file_path.is_file():
            rel = file_path.relative_to(clone_dir)
            all_files.append({
                "path": str(rel),
                "name": file_path.name,
                "ext": file_path.suffix.lower()
            })
    
    # Extract functions and APIs
    functions = []
    apis = []
    errors = []
    
    for file_info in all_files:
        ext = file_info['ext']
        if ext not in ['.go', '.py', '.js', '.ts', '.vue', '.jsx', '.tsx']:
            continue
            
        file_path = clone_dir / file_info['path']
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
        except:
            continue
        
        if ext == '.go':
            # Extract functions
            funcs = re.findall(r'func\s+(\w+)\s*\(', content)
            for f in funcs:
                functions.append({
                    "name": f,
                    "file": file_info['path'],
                    "calls": []
                })
            # Extract API routes
            routes = re.findall(r'(?:router|r|group)\.(?:GET|POST|PUT|DELETE)\s*\(\s*"([^"]+)"', content)
            for r in routes:
                apis.append({"endpoint": r, "file": file_info['path']})
            # Extract errors
            errs = re.findall(r'(Err\w+)\s*=\s*errors\.New', content)
            for e in errs:
                errors.append({"code": e, "file": file_info['path']})
                
        elif ext in ['.py']:
            funcs = re.findall(r'def\s+(\w+)\s*\(', content)
            for f in funcs:
                functions.append({
                    "name": f,
                    "file": file_info['path'],
                    "calls": []
                })
            routes = re.findall(r'@(?:app|router)\.(?:get|post|put|delete)\s*\(\s*[\'"]([^\'"]+)[\'"]', content)
            for r in routes:
                apis.append({"endpoint": r, "file": file_info['path']})
                
        elif ext in ['.js', '.ts', '.vue', '.jsx', '.tsx']:
            funcs = re.findall(r'(?:function|const)\s+(\w+)\s*[=\(]', content)
            for f in funcs:
                functions.append({
                    "name": f,
                    "file": file_info['path'],
                    "calls": []
                })
            routes = re.findall(r'(?:app|router)\.(?:get|post|put|delete)\s*\(\s*[\'"]([^\'"]+)[\'"]', content)
            for r in routes:
                apis.append({"endpoint": r, "file": file_info['path']})
    
    # Build module list
    modules_set = set()
    for f in functions + apis:
        if not f.get('file'):
            continue
        fp = f['file']
        if '\\' in fp:
            modules_set.add(fp.split('\\')[0])
        elif '/' in fp:
            modules_set.add(fp.split('/')[0])
        else:
            modules_set.add(str(Path(fp).parts[0]) if Path(fp).parts else 'root')
    modules = list(modules_set)
    
    # Generate index
    index_data = {
        "project": project_name,
        "repo": repo_url,
        "scanned_at": datetime.now().isoformat(),
        "modules": modules,
        "functions": functions,
        "apis": apis,
        "errors": errors,
        "total_files": len(all_files)
    }
    
    # Save JSON
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / "full_index.json", 'w', encoding='utf-8') as f:
        json.dump(index_data, f, ensure_ascii=False, indent=2)
    
    # Generate Markdown files
    generate_markdown_index(output_dir, index_data)
    
    print(f"[DONE] Scan complete!")
    print(f"   Project: {project_name}")
    print(f"   Modules: {len(modules)}")
    print(f"   Functions: {len(functions)}")
    print(f"   API: {len(apis)}")
    print(f"   Output: {output_dir}")
    
    # Cleanup temp directory
    shutil.rmtree(clone_dir, ignore_errors=True)
    
    return index_data

def generate_markdown_index(output_dir: Path, data: dict):
    """Generate Markdown index files"""
    
    # INDEX.md
    index_md = f"""# {data['project']} - Code Index

- **Repo**: {data['repo']}
- **Scanned**: {data['scanned_at']}
- **Modules**: {len(data['modules'])}
- **Functions**: {len(data['functions'])}
- **APIs**: {len(data['apis'])}

## Modules

{chr(10).join('- ' + m for m in data['modules'])}

## Navigation

- [Functions](FUNCTIONS.md)
- [APIs](APIS.md)
- [Errors](ERRORS.md)
"""
    (output_dir / "INDEX.md").write_text(index_md, encoding='utf-8')
    
    # FUNCTIONS.md
    funcs_by_file = {}
    for func in data['functions']:
        fp = func['file']
        if fp not in funcs_by_file:
            funcs_by_file[fp] = []
        funcs_by_file[fp].append(func)
    
    funcs_md = "# Functions\n\n"
    for fp, funcs in sorted(funcs_by_file.items()):
        funcs_md += f"\n## {fp}\n\n"
        for f in funcs:
            funcs_md += f"- `{f['name']}()`\n"
    (output_dir / "FUNCTIONS.md").write_text(funcs_md, encoding='utf-8')
    
    # APIS.md
    apis_by_file = {}
    for api in data['apis']:
        fp = api['file']
        if fp not in apis_by_file:
            apis_by_file[fp] = []
        apis_by_file[fp].append(api)
    
    apis_md = "# API Endpoints\n\n"
    for fp, apis in sorted(apis_by_file.items()):
        apis_md += f"\n## {fp}\n\n"
        for a in apis:
            apis_md += f"- `{a['endpoint']}`\n"
    (output_dir / "APIS.md").write_text(apis_md, encoding='utf-8')
    
    # ERRORS.md
    errs_by_file = {}
    for err in data['errors']:
        fp = err['file']
        if fp not in errs_by_file:
            errs_by_file[fp] = []
        errs_by_file[fp].append(err)
    
    errs_md = "# Error Codes\n\n"
    for fp, errs in sorted(errs_by_file.items()):
        errs_md += f"\n## {fp}\n\n"
        for e in errs:
            errs_md += f"- `{e['code']}`\n"
    if not data['errors']:
        errs_md += "\n(No error codes found)\n"
    (output_dir / "ERRORS.md").write_text(errs_md, encoding='utf-8')

def main():
    ensure_dirs()
    
    if len(sys.argv) < 2:
        print("Usage: python radar_scan.py <repo_url> [project_name]")
        print("Example: python radar_scan.py https://github.com/user/repo.git myproject")
        sys.exit(1)
    
    repo_url = sys.argv[1]
    # Extract project name from URL
    project_name = sys.argv[2] if len(sys.argv) > 2 else None
    if not project_name:
        # From URL extract
        match = re.search(r'/([^/]+?)(?:\.git)?$', repo_url)
        project_name = match.group(1) if match else "unknown"
    
    output_dir = CODE_INDEXES / project_name
    
    # If index exists, warn user
    if output_dir.exists():
        print(f"[WARN] Index exists: {output_dir}")
        print(f"   Will overwrite existing index")
    
    try:
        scan_repository(repo_url, project_name, output_dir)
    except Exception as e:
        print(f"[ERROR] Scan failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
