"""Finer party types for the lower-court-direction classifier in build_models.py.

SCDB codes every petitioner and respondent (codes 100+ are private parties: accused, business, union, ...); a pending
case has only a name, so party_type_from_name() guesses the same types from the name and the question presented.
party_type_from_code() maps SCDB codes to the same labels (training side). Labels: federal, state, local (from
build_models.party_class), accused (person charged, convicted, held or seeking habeas), business, org (union,
association, church, nonprofit, tribe, advocacy group), person (any other individual).
Used by build_models.py (lc_estimates, pending cases) and checked by scripts/lc_direction_eval.py.
"""
import json, os, re

_HERE = os.path.dirname(os.path.abspath(__file__))
_CB = json.load(open(os.path.join(_HERE, '..', 'data', 'raw', 'scdb', 'codebook', 'petitioner.json'), encoding='utf-8'))
ACCUSED = {100, 110, 126, 136, 137, 175, 213, 215, 217, 142}
_BUS = re.compile(r'business|corporation|company|manufactur|bank|airline|railroad|insurance|utility|brewery|distribut|broker|firm|construction|'
                  r'operator|seller|vendor|retail|franchis|employer|management|publisher|trade|carrier|network|station|developer|cable|theater|'
                  r'restaurant|mall|shipper|oil|mining|mine|drug|hospital|owner|creditor|investor|inventor|author', re.I)
_ORG = re.compile(r'union|organization|association|nonprofit|club|committee|church|religious|public interest|environmental|tribe|indian|consumer', re.I)


def party_type_from_code(code, cls):
    if cls != 'other':
        return cls
    try:
        c = int(float(code))
    except Exception:
        return 'other'
    if c in ACCUSED:
        return 'accused'
    t = _CB.get(str(c), '')
    if _ORG.search(t):
        return 'org'
    if _BUS.search(t):
        return 'business'
    return 'person'


_NAME_ORG = re.compile(r'\b(Union|Association|Assn|Foundation|Church|Diocese|Archdiocese|Parish|Council|League|Society|Committee|Institute|Fund|Coalition|'
                       r'Alliance|Tribe|Tribal|Nation|Band|Party|Missionaries|Catholic|Baptist|Lutheran|Jewish|Muslim|ACLU|NAACP|Sierra Club|Planned Parenthood|'
                       r'Fellowship|Ministr(?:y|ies)|Congregation|Synagogue|Mosque|Temple|Brotherhood|Local \d+|AFL|CIO|Teamsters|Workers|Employees|'
                       r'Citizens|Voters|Families|Parents|Students|Network|Center|Centre|Clinic|Hospital|University|College|School|Academy|Chamber|'
                       r'Organization|Federation|Guild|Society|Project|Defense Fund|Watch|Action|Rights|Justice)\b', re.I)
_NAME_BUS = re.compile(r'\b(Inc|Incorporated|Corp|Corporation|Co|Company|LLC|L\.L\.C|Ltd|Limited|LP|L\.P|LLP|PLC|Bank|Bancorp|Energy|Holdings|Group|Airlines?|'
                       r'Railroad|Railway|Insurance|Assurance|Partners|Partnership|Enterprises|Industries|Technologies|Systems|Motors|Pharma\w*|Services|'
                       r'Oil|Gas|Petroleum|Steel|Mining|Foods|Stores|Casinos?|Media|Broadcasting|Communications|Telecom|Capital|Trust|Properties|Realty|'
                       r'Entertainment|Games|Labs|Laboratories|Products|Manufacturing|Brands|Resources|Utilities|Electric|Power|Chemical|Pipeline|Transmission|'
                       r'Investment|Financial|Securities|Mortgage|Credit|Software|Apple|Amazon|Google|Meta|Facebook|Intel|Paramount|PepsiCo|Epic Games)\b', re.I)
_GOV_NAME = re.compile(r'\b(United States|Congress|Secretary|Attorney General|Department|Commission(?:er)?|Board|Agency|Administration|Service|Bureau|'
                       r'Director|Warden|Sheriff|Governor|County|City|State|Commonwealth|District Attorney|Judge|Court|Officer|Police|Superintendent|'
                       r'Commissioner|Mayor|Village|Town|Township|Authority|Regents|Trustees|Legislature|Senate|House|President|Administrator)\b', re.I)
_CRIM = re.compile(r'\b(defendant|convict\w*|prisoner|inmate|habeas|sentenc\w*|indict\w*|criminal|guilty|death penalty|capital|conviction|incarcerat\w*|'
                   r'Miranda|parole|probation|supervised release)\b', re.I)


def party_type_from_name(name, cls, text=''):
    """Type of one side from its docket/case name; cls is the coarse federal/state/local/other class."""
    if cls != 'other':
        return cls
    n = re.sub(r'\bet al\.?', '', name or '', flags=re.I).strip(' ,.')
    if _NAME_BUS.search(n):
        return 'business'
    if _NAME_ORG.search(n):
        return 'org'
    if _CRIM.search(text or ''):
        return 'accused'
    return 'person'
