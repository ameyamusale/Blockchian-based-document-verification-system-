"""Apply V5 overlay to the nested project from the pinned OCR checkout.
No git operations or network access. Refuses unexpected source layouts.
"""
import argparse
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent
PIN = '7a996ac5ce4e47a3569b8f2b4135d4869c3b1feb'

def integrate(project):
    project = Path(project).resolve()
    backend = project / 'backend'
    main = backend / 'app/main.py'
    docs = backend / 'app/api/routes/documents.py'
    changes = [(main, 'from app.api.routes import documents, health, pages', 'from app.api.routes import documents, health, pages, tampering'),
               (main, 'app.include_router(documents.router)', 'app.include_router(documents.router)\napp.include_router(tampering.router)'),
               (docs, 'from app.services.blockchain_service import get_document', 'from app.services.blockchain_service import get_document\nfrom app.services.tampering.integration import analyze_upload\nfrom starlette.concurrency import run_in_threadpool'),
               (docs, '    result["document"]["hash"] = file_hash\n    return result', '    result["document"]["hash"] = file_hash\n    result["tampering"] = await run_in_threadpool(analyze_upload, safe_filename, file_bytes)\n    return result')]
    changes.append((project / "frontend/result.html", '<script src="/static/app.js"></script>', '<script src="/static/app.js"></script>\n    <script src="/static/tampering.js"></script>'))
    pending = {}
    for path, old, new in changes:
        content = pending.get(path, path.read_text(encoding='utf-8'))
        if new in content:
            continue
        if content.count(old) != 1:
            raise ValueError(f'Unexpected OCR source: {path}')
        pending[path] = content.replace(old, new, 1)
    copies = []
    for rel in ['app/services/tampering', 'app/api/routes/tampering.py', 'ml', 'tests']:
        source = ROOT / 'backend' / rel
        for file in ([source] if source.is_file() else source.rglob('*')):
            if not file.is_file() or '__pycache__' in file.parts or file.suffix == '.pyc':
                continue
            dest = backend / file.relative_to(ROOT / 'backend')
            if dest.exists() and dest.read_bytes() != file.read_bytes():
                raise ValueError(f'Conflicting contribution file: {dest}')
            copies.append((file, dest))
    source = ROOT / "frontend/tampering.js"
    dest = project / "frontend/tampering.js"
    if dest.exists() and dest.read_bytes() != source.read_bytes():
        raise ValueError(f"Conflicting frontend file: {dest}")
    copies.append((source, dest))
    for file, dest in copies:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, dest)
    for path, content in pending.items():
        path.write_text(content, encoding='utf-8')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', help='Nested Blockchian-based-document-verification-system--Dhruv directory')
    integrate(parser.parse_args().project)
    print('Local integration applied; install overlay requirements and run tests.')
