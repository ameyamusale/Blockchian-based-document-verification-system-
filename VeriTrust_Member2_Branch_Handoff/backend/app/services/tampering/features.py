"""Deterministic PDF forensic features; no filename or identity inputs."""
from collections import Counter
from statistics import pstdev
import pymupdf as fitz

FEATURE_NAMES = ('objects_per_page','streams_per_page','white_fills_per_page','redactions_per_page','fonts_per_page','font_sizes_per_page','font_size_std','rare_style_fraction','overlapping_spans_per_page','white_fill_text_overlaps_per_page','images_per_page','drawings_per_page')
MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 20

class UnsupportedPDF(ValueError):
    pass

def extract(data: bytes):
    if not data or len(data)>MAX_BYTES:
        raise UnsupportedPDF('Empty PDF or size limit exceeded')
    try:
        doc = fitz.open(stream=data, filetype='pdf')
    except Exception as exc:
        raise UnsupportedPDF('Invalid PDF') from exc
    with doc:
        if not doc.is_pdf or doc.needs_pass or not 0 < len(doc) <= MAX_PAGES:
            raise UnsupportedPDF('Unsupported, encrypted or oversized PDF')
        if doc.is_repaired:
            raise UnsupportedPDF('PDF required structural repair')
        counts = Counter(); sizes=[]; styles=Counter(); evidence=[]
        def add(page, kind, rect, description):
            if len(evidence)<100:
                evidence.append(dict(page=page, type=kind, bounding_box=list(rect) if rect is not None else None, description=description))
        for p in doc:
            spans=[s for b in p.get_text('dict', flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)['blocks'] if 'lines' in b for l in b['lines'] for s in l['spans'] if s['text'].strip()]
            if not spans:
                raise UnsupportedPDF('Page without extractable text; scanned PDFs unsupported')
            if len(spans)>2000:
                raise UnsupportedPDF('Page text complexity limit exceeded')
            rects=[fitz.Rect(s['bbox']) for s in spans]
            counts['streams']+=len(p.get_contents()); counts['fonts']+=len({s['font'] for s in spans}); counts['sizes']+=len({round(s['size'],2) for s in spans})
            sizes.extend(s['size'] for s in spans); styles.update((s['font'],round(s['size'],2)) for s in spans)
            counts['images']+=len(p.get_image_info())
            drawings=p.get_drawings(); counts['drawings']+=len(drawings)
            if len(drawings)>3000:
                raise UnsupportedPDF('Page drawing complexity limit exceeded')
            for d in drawings:
                fill=d.get('fill'); r=d['rect']
                if fill and all(v>=.99 for v in fill) and r.get_area()>0:
                    counts['white']+=1
                    hits=sum((r & t).get_area() > .25*t.get_area() for t in rects if t.get_area()>0)
                    counts['white_overlap']+=hits
                    add(p.number+1,'white_fill',r,'White-filled drawing; may be legitimate. Intersects %d extracted text spans.'%hits)
            for i,r in enumerate(rects):
                for t in rects[i+1:]:
                    area=min(r.get_area(),t.get_area())
                    if area>0 and (r&t).get_area()>.5*area:
                        counts['overlap']+=1
                        add(p.number+1,'text_overlap',r&t,'Substantial overlap between extracted text spans; not proof of editing.')
        redactions=sum(doc.xref_get_key(x,'Subtype')[1]=='/Redact' for x in range(1,doc.xref_length()))
        if redactions:
            add(None,'redaction_object',None,'PDF contains redaction objects, possibly historical or unused.')
        n=len(doc)
        values=((doc.xref_length()-1)/n,counts['streams']/n,counts['white']/n,redactions/n,counts['fonts']/n,counts['sizes']/n,pstdev(sizes),sum(v for v in styles.values() if v==1)/len(sizes),counts['overlap']/n,counts['white_overlap']/n,counts['images']/n,counts['drawings']/n)
        return dict(zip(FEATURE_NAMES,values)),evidence
