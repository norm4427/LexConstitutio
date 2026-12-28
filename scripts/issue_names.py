"""Splits a Supreme Court Database issue label into the issue's name and the codebook's note on it (used by build_issues.py)."""
import re


def split_label(label):
    """'national supremacy: state tax (cf. state tax) Note: in the ...' -> ('national supremacy: state tax', 'Cf. state tax. In the ...')"""
    name, _, note = re.sub(r'\s+', ' ', label).strip().partition('Note: ')
    if '. cf. ' in name:   # one label (100030) has its note without the word
        name, rest = name.split('. cf. ', 1)
        note = 'cf. ' + rest + (' ' + note if note else '')
    refs = re.findall(r'\((cf\. [^()]*)\)', name)
    name = re.sub(r'\s*\(cf\. [^()]*\)', '', name).strip().rstrip('.:').strip()
    name += ')' * (name.count('(') - name.count(')'))   # 80160 closes one of its two parentheses
    if note.startswith('prior to '):   # "prior to 2014 Release 01, id = 10595": the database's own renumbering
        note = ''
    parts = [r for r in refs if not re.fullmatch(r'cf\. \d+', r)] + [note.strip()]   # "cf. 753" is an old code number
    return name, ' '.join(p[0].upper() + p[1:].rstrip('.') + '.' for p in parts if p)


def split_labels(labels, notes=None):
    """(names, notes) by code. Names already split come back unchanged, with the notes they had."""
    names, out = {}, dict(notes or {})
    for code, label in labels.items():
        names[code], note = split_label(label)
        if note:
            out[code] = note
    return names, {c: out[c] for c in names if c in out}
