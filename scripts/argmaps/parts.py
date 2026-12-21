"""The pieces an argument map is written with; documented in scripts/argument_maps.py."""

# Cases whose text on the site is missing, incomplete, or run together as one opinion. Their quotations are checked page by
# page against a PDF, which names the author in its running heads: None takes the case's own PDF from scotus.js.
PDF_CASES = {
    '2012/12-96': None,          # Shelby County: the Ginsburg dissent is run into Justice Thomas's concurrence
    '1900-1940/198us45': None,   # Lochner: the site's scan is garbled in places
    '1972/71-1332': None,        # Rodriguez: likewise, in the Marshall dissent
}

KINDS = [
    ('text', 'Text and principle'),
    ('history', 'History'),
    ('structure', 'Structure and the courts’ role'),
    ('precedent', 'Precedent'),
    ('facts', 'The facts and the record'),
    ('consequences', 'Purposes and consequences'),
]


def Q(cid, text, who=''):
    return (cid, text, who)


def A(id, kind, claim, quotes, answers=()):
    return dict(id=id, k=kind, t=claim, q=list(quotes), ans=list(answers))


def SIDE(id, label, who, summary, args):
    return dict(id=id, t=label, who=who, s=summary, args=list(args))


def MAP(id, question, case, context, held, sides, later=None):
    return dict(id=id, t=question, c=case, s=context, held=held, sides=list(sides), later=later)
