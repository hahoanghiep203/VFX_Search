from __future__ import annotations

import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

from lxml import etree


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}
Q = lambda name: f"{{{W}}}{name}"


def paragraph_text(p: etree._Element) -> str:
    return "".join(t.text or "" for t in p.xpath(".//w:t", namespaces=NS)).strip()


def paragraph_style(p: etree._Element) -> str:
    node = p.find("./w:pPr/w:pStyle", namespaces=NS)
    if node is None:
        return ""
    return node.get(Q("val"), "")


def clone_run_with_text(template_run: etree._Element, text: str) -> etree._Element:
    run = etree.Element(Q("r"))
    rpr = template_run.find("./w:rPr", namespaces=NS)
    if rpr is not None:
        run.append(etree.fromstring(etree.tostring(rpr)))
    t = etree.SubElement(run, Q("t"))
    if text.startswith(" ") or text.endswith(" "):
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    return run


def hyperlink_run(template_run: etree._Element, text: str, anchor: str) -> etree._Element:
    link = etree.Element(Q("hyperlink"))
    link.set(Q("anchor"), anchor)
    link.set(Q("history"), "1")

    run = etree.Element(Q("r"))
    rpr = template_run.find("./w:rPr", namespaces=NS)
    if rpr is not None:
        run.append(etree.fromstring(etree.tostring(rpr)))
    else:
        rpr = etree.SubElement(run, Q("rPr"))

    color = etree.SubElement(rpr, Q("color"))
    color.set(Q("val"), "0563C1")
    underline = etree.SubElement(rpr, Q("u"))
    underline.set(Q("val"), "single")

    t = etree.SubElement(run, Q("t"))
    t.text = text
    link.append(run)
    return link


def add_bookmark_to_reference_number(p: etree._Element, ref_num: int, bookmark_id: int) -> None:
    bookmark_name = f"Ref_{ref_num}"
    if p.xpath(f'.//w:bookmarkStart[@w:name="{bookmark_name}"]', namespaces=NS):
        return

    first_run = p.find("./w:r", namespaces=NS)
    if first_run is None:
        return

    start = etree.Element(Q("bookmarkStart"))
    start.set(Q("id"), str(bookmark_id))
    start.set(Q("name"), bookmark_name)

    end = etree.Element(Q("bookmarkEnd"))
    end.set(Q("id"), str(bookmark_id))

    p.insert(p.index(first_run), start)
    p.insert(p.index(first_run) + 1, end)


def link_citations_in_paragraph(p: etree._Element, valid_refs: set[int]) -> int:
    text = paragraph_text(p)
    matches = [m for m in re.finditer(r"\[(\d+)\]", text) if int(m.group(1)) in valid_refs]
    if not matches:
        return 0

    template_run = p.find(".//w:r", namespaces=NS)
    if template_run is None:
        template_run = etree.Element(Q("r"))

    ppr = p.find("./w:pPr", namespaces=NS)
    for child in list(p):
        if child is not ppr:
            p.remove(child)

    cursor = 0
    for match in matches:
        if match.start() > cursor:
            p.append(clone_run_with_text(template_run, text[cursor : match.start()]))
        ref_num = int(match.group(1))
        p.append(hyperlink_run(template_run, match.group(0), f"Ref_{ref_num}"))
        cursor = match.end()
    if cursor < len(text):
        p.append(clone_run_with_text(template_run, text[cursor:]))

    return len(matches)


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python link_docx_citations.py <docx>", file=sys.stderr)
        return 2

    docx_path = Path(sys.argv[1]).resolve()
    if not docx_path.exists():
        raise FileNotFoundError(docx_path)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        with zipfile.ZipFile(docx_path, "r") as zin:
            entries = {name: zin.read(name) for name in zin.namelist()}

        document_name = next(
            name for name in entries if name.replace("\\", "/") == "word/document.xml"
        )
        root = etree.fromstring(entries[document_name])

        existing_ids = [
            int(node.get(Q("id")))
            for node in root.xpath("//w:bookmarkStart[@w:id]", namespaces=NS)
            if (node.get(Q("id")) or "").isdigit()
        ]
        next_id = max(existing_ids, default=0) + 1

        references: set[int] = set()
        in_references = False
        for p in root.xpath("//w:p", namespaces=NS):
            style = paragraph_style(p)
            text = paragraph_text(p)
            if style == "Heading1" and text == "REFERENCES":
                in_references = True
                continue
            if style == "Heading1" and text == "APPENDIX":
                in_references = False
            if not in_references or style != "Bibliography":
                continue
            match = re.fullmatch(r"\[(\d+)\]", text)
            if not match:
                continue
            ref_num = int(match.group(1))
            references.add(ref_num)
            add_bookmark_to_reference_number(p, ref_num, next_id)
            next_id += 1

        linked = 0
        in_references = False
        for p in root.xpath("//w:p", namespaces=NS):
            style = paragraph_style(p)
            text = paragraph_text(p)
            if style == "Heading1" and text == "REFERENCES":
                in_references = True
                continue
            if style == "Heading1" and text == "APPENDIX":
                in_references = False
            if in_references or style == "Bibliography" or style.startswith("TOC"):
                continue
            linked += link_citations_in_paragraph(p, references)

        entries[document_name] = etree.tostring(
            root,
            xml_declaration=True,
            encoding="UTF-8",
            standalone="yes",
        )

        backup = docx_path.with_suffix(".before_citation_links.docx")
        if not backup.exists():
            shutil.copy2(docx_path, backup)

        output = tmp_path / docx_path.name
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zout:
            for name, data in entries.items():
                zout.writestr(name, data)
        shutil.move(str(output), docx_path)

    print(f"Linked {linked} citation(s) to {len(references)} reference bookmark(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
