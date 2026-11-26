"""Synthetic Contract Generator for BharatContract AI.

Generates 30 realistic commercial fake contracts for each major contract section/type:
- MSA (Master Services Agreement)
- NDA (Non-Disclosure Agreement)
- Employment (Executive & Staff Employment Agreements)
- Vendor (Vendor Procurement & Supply Agreements)
- Lease (Commercial Office & Retail Lease Agreements)
- Service (SaaS & Managed Cloud Services Agreements)
- SPA (Share Purchase / M&A Agreements)
- Consulting (Strategic Advisory & Consulting Agreements)

Total: 8 categories x 30 contracts = 240 comprehensive, realistic contracts.
Each contract features realistic parties (CIN, GSTIN, PAN), structured clauses
(15-30 clauses per contract), Indian & cross-border statutory compliance
(Indian Contract Act 1872, Arbitration and Conciliation Act 1996, Stamp Duty, TDS),
and diverse risk profiles.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Dict, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "fake_contracts"

CATEGORIES = [
    "MSA",
    "NDA",
    "Employment",
    "Vendor",
    "Lease",
    "Service",
    "SPA",
    "Consulting",
]

INDIAN_CITIES = [
    ("Bengaluru", "Karnataka"),
    ("Mumbai", "Maharashtra"),
    ("New Delhi", "Delhi"),
    ("Hyderabad", "Telangana"),
    ("Chennai", "Tamil Nadu"),
    ("Pune", "Maharashtra"),
    ("Gurugram", "Haryana"),
    ("Noida", "Uttar Pradesh"),
    ("Ahmedabad", "Gujarat"),
    ("Kolkata", "West Bengal"),
]

COMPANIES_A = [
    ("Nexus InfoTech Private Limited", "U72200KA2018PTC112345", "29AAAAA0000A1Z5"),
    ("Bharat Dynamics Software Solutions Ltd", "L72900DL2015PLC283921", "07BBBBB1111B2Z6"),
    ("Aura Cloud Systems Private Limited", "U74999MH2019PTC324156", "27CCCCC2222C3Z7"),
    ("Veda Analytics & AI Labs LLP", "AAR-4521", "36DDDDD3333D4Z8"),
    ("Zenith Digital Enterprises Pvt Ltd", "U67190TG2020PTC145678", "36EEEEE4444E5Z9"),
    ("Kaveri Telematics India Pvt Ltd", "U31909TN2017PTC109876", "33FFFFF5555F6Z1"),
    ("Paramount FinTech Services Ltd", "L65990HR2014PLC052134", "06GGGGG6666G7Z2"),
    ("Shakti Power & Infrastructure Corp", "L40100GJ2012PLC071239", "24HHHHH7777H8Z3"),
    ("Trident Logistical Systems Pvt Ltd", "U63090WB2016PTC210456", "19IIIII8888I9Z4"),
    ("Sahyadri Biopharma Innovations LLP", "AAW-9812", "27JJJJJ9999J1Z5"),
]

COMPANIES_B = [
    ("Bluepeak Technologies Limited", "L72200KA2016PLC091234", "29KKKKK0123K1Z6"),
    ("Apex Global Logistics Solutions Inc", "DELAWARE-5829104", "FOREIGN-N/A"),
    ("Indus Retail & Commerce Private Limited", "U52100MH2017PTC295431", "27LLLLL1234L2Z7"),
    ("Vanguard Enterprise Software B.V.", "NL-89214712", "FOREIGN-N/A"),
    ("Orion Consumer Goods India Pvt Ltd", "U15400TN2015PTC101452", "33MMMMM2345M3Z8"),
    ("Horizon Supply Chain India Ltd", "L63020DL2013PLC251892", "07NNNNN3456N4Z9"),
    ("Starlight Media & Entertainment LLP", "AAM-6543", "27OOOOO4567O5Z1"),
    ("Cognitive Quantum Networks Private Limited", "U72900TG2021PTC152341", "36PPPPP5678P6Z2"),
    ("Pinnacle Manufacturing India Pvt Ltd", "U29253HR2018PTC073912", "06QQQQQ6789Q7Z3"),
    ("Titanium HealthTech Solutions Ltd", "L85110KA2019PLC124567", "29RRRRR7890R8Z4"),
]

INDIVIDUALS = [
    "Vikramaditya Sharma",
    "Ananya Deshmukh",
    "Rajeshwari Sundaram",
    "Arjun Venkataraman",
    "Pooja Singhania",
    "Aditya Narayan Rao",
    "Sneha Kulkarni",
    "Karan Malhotra",
    "Dr. Meenakshi Iyer",
    "Siddharth Chawla",
    "Rohan Banerjee",
    "Divya Nambiar",
]

DATES_2024_2026 = [
    "15 January 2024",
    "1 February 2024",
    "28 March 2024",
    "15 April 2024",
    "1 May 2024",
    "12 June 2024",
    "1 July 2024",
    "15 August 2024",
    "1 October 2024",
    "15 November 2024",
    "10 January 2025",
    "1 March 2025",
    "15 April 2025",
    "1 July 2025",
    "15 September 2025",
    "1 December 2025",
    "15 January 2026",
    "28 February 2026",
    "15 March 2026",
    "1 May 2026",
]


def _pick_parties(category: str, seed: int) -> Tuple[str, str, str, str, str, str]:
    rng = random.Random(seed)
    comp_a = rng.choice(COMPANIES_A)
    if category == "Employment":
        indiv = rng.choice(INDIVIDUALS)
        return (comp_a[0], indiv, comp_a[1], "N/A (Individual PAN: ABCDE1234F)", comp_a[2], "N/A")
    comp_b = rng.choice(COMPANIES_B)
    return (comp_a[0], comp_b[0], comp_a[1], comp_b[1], comp_a[2], comp_b[2])


def generate_contract_text(category: str, index: int) -> Tuple[str, str, Dict]:
    seed = hash(f"{category}_{index}") & 0xFFFFFFFF
    rng = random.Random(seed)

    party1, party2, id1, id2, gst1, gst2 = _pick_parties(category, seed)
    city, state = rng.choice(INDIAN_CITIES)
    date = rng.choice(DATES_2024_2026)

    title = f"{category.upper()} Agreement #{index:02d} — {party1} & {party2}"
    if category == "Employment":
        title = f"Executive Employment Contract #{index:02d} — {party1} and {party2}"
    elif category == "NDA":
        title = f"Mutual Non-Disclosure Agreement #{index:02d} — {party1} and {party2}"
    elif category == "Lease":
        title = f"Commercial Lease Agreement #{index:02d} — {party1} and {party2}"

    # Indian Stamp Act & TDS
    stamp_duty_amount = rng.choice([100, 200, 500, 1000, 5000])
    stamp_duty_clause = (
        f"This Agreement shall be stamped in accordance with the provisions of the {state} Stamp Act "
        f"with a stamp duty of INR {stamp_duty_amount}/- payable by the {'Customer' if category in ['MSA', 'Service'] else 'Lessee' if category == 'Lease' else 'Company'}."
    )
    tds_rate = rng.choice(["2%", "10%"])
    tds_section = rng.choice(["Section 194C", "Section 194J"])
    tax_clause = (
        f"All payments under this Agreement shall be subject to deduction of Tax at Source (TDS) "
        f"at the rate of {tds_rate} pursuant to {tds_section} of the Income Tax Act, 1961. "
        f"Invoices shall clearly quote GSTIN: {gst1} and GSTIN: {gst2} with applicable Goods and Services Tax charged additionally."
    )

    # Arbitration & Law
    arb_seat = rng.choice([city, "New Delhi", "Mumbai", "Singapore", "London"])
    arb_venue = city if arb_seat in ["Singapore", "London"] else arb_seat
    law = "laws of India" if rng.random() > 0.15 else "laws of England and Wales"

    # Liability & Indemnity risks
    has_uncapped_liability = rng.random() < 0.35
    if has_uncapped_liability:
        liability_text = (
            "TO THE MAXIMUM EXTENT PERMITTED UNDER APPLICABLE LAW, NEITHER PARTY SHALL BE SUBJECT TO ANY CAP "
            "OR LIMITATION OF LIABILITY ARISING OUT OF OR RELATING TO BREACH OF THIS AGREEMENT, INDEMNITY OBLIGATIONS, "
            "OR BREACH OF CONFIDENTIALITY, AND LIABILITY SHALL BE UNLIMITED."
        )
    else:
        liability_cap = rng.choice(
            ["fees paid in the preceding 12 months", "INR 50,00,000/-", "INR 1,00,00,000/-"]
        )
        liability_text = (
            f"The aggregate total liability of either party arising under or in connection with this Agreement "
            f"shall be strictly capped at an amount equal to {liability_cap}. In no event shall either party be liable "
            f"for indirect, incidental, or consequential damages."
        )

    # Termination
    auto_renew = rng.random() < 0.40
    term_text = (
        f"This Agreement commences on {date} (the 'Effective Date') and continues for an initial period of "
        f"{rng.choice([1, 2, 3, 5])} year(s). "
        + (
            "Thereafter, this Agreement shall automatically renew for successive 1-year terms unless either party provides written notice of non-renewal at least 60 days prior to the expiration date."
            if auto_renew
            else "Upon expiry of the initial term, the Agreement may be renewed by mutual written consent."
        )
    )

    # Non-compete
    non_compete_years = rng.choice([1, 2, 3])
    non_compete_text = (
        f"During the term of this Agreement and for a period of {non_compete_years} year(s) post-termination, "
        f"the receiving party / employee shall not directly or indirectly engage in any business competing with "
        f"the company within the territory of India. (Subject to Section 27 of the Indian Contract Act, 1872)."
    )

    # 15 to 25 structured clauses
    clauses = [
        (
            "1. PARTIES & RECITALS",
            f"This Agreement is entered into on {date} at {city}, {state}, India by and between:\n"
            f"1. {party1}, a company incorporated under the laws of India, having its registered office at {city}, {state} (CIN/LLPIN: {id1}, GSTIN: {gst1}) ('First Party'); and\n"
            f"2. {party2}, having office / address at {city}, {state} (ID: {id2}, GSTIN: {gst2}) ('Second Party').",
        ),
        (
            "2. DEFINITIONS & INTERPRETATION",
            "2.1 'Confidential Information' refers to all technical, business, legal, commercial, and financial data disclosed by one party to the other.\n"
            "2.2 'Applicable Law' means all statutes, enactments, acts of legislature or parliament, rules, and regulations in force in India.\n"
            "2.3 'Intellectual Property' means all patents, trademarks, copyrights, trade secrets, algorithms, and registered designs.",
        ),
        (
            "3. SCOPE OF ENGAGEMENT",
            "The Second Party agrees to perform and deliver services, obligations, or covenants specified in Schedule A in accordance with industry benchmarks, high professional standards, and timelines mutually agreed.",
        ),
        ("4. TERM AND DURATION", term_text),
        (
            "5. FEES, INVOICING & PAYMENT TERMS",
            f"The First Party shall pay invoices raised by the Second Party within {rng.choice([15, 30, 45, 60])} days of receipt. Late payments shall incur interest at {rng.choice(['12%', '18%'])} per annum.",
        ),
        ("6. STATUTORY COMPLIANCE, TDS & GST", tax_clause),
        ("7. STAMP DUTY & REGISTRATION", stamp_duty_clause),
        (
            "8. CONFIDENTIALITY & NON-DISCLOSURE",
            "Each party agrees to hold the other party's Confidential Information in strictest confidence and not disclose such information to any third party for a period of 5 years following termination of this Agreement, except as required by judicial process.",
        ),
        (
            "9. INTELLECTUAL PROPERTY & OWNERSHIP",
            "All works, inventions, designs, source code, and deliverables created under this Agreement shall constitute 'work made for hire' and ownership shall automatically vest in the First Party under Section 17 of the Copyright Act, 1957.",
        ),
        ("10. NON-SOLICITATION & NON-COMPETITION", non_compete_text),
        (
            "11. DATA PRIVACY & PERSONAL DATA PROTECTION",
            "Both parties covenant to comply strictly with the Digital Personal Data Protection Act, 2023 (DPDP Act) and applicable Information Technology Rules. The data processor shall maintain robust ISO 27001 compliant technical security safeguards.",
        ),
        (
            "12. REPRESENTATIONS AND WARRANTIES",
            "Each party represents and warrants that it has full corporate power, authority, and requisite approvals to execute, deliver, and perform its obligations under this Agreement and will comply with all anti-bribery regulations under the Prevention of Corruption Act, 1988.",
        ),
        (
            "13. INDEMNIFICATION",
            "The Second Party shall indemnify, defend, and hold harmless the First Party, its directors, officers, and employees against any losses, third-party claims, damages, liabilities, costs, and legal fees pursuant to Sections 124 and 125 of the Indian Contract Act, 1872.",
        ),
        ("14. LIMITATION OF LIABILITY", liability_text),
        (
            "15. TERMINATION & DEFAULT",
            f"Either party may terminate this Agreement immediately upon written notice if the other party commits a material breach and fails to cure such breach within {rng.choice([15, 30])} days of written notice. The First Party may terminate for convenience with {rng.choice([30, 60, 90])} days notice.",
        ),
        (
            "16. DISPUTE RESOLUTION & ARBITRATION",
            f"Any dispute or difference arising out of this Agreement shall be referred to arbitration in accordance with the Arbitration and Conciliation Act, 1996. The seat of arbitration shall be {arb_seat}, the venue shall be {arb_venue}, and proceedings shall be conducted in English before a sole arbitrator.",
        ),
        (
            "17. GOVERNING LAW & JURISDICTION",
            f"This Agreement shall be construed, interpreted, and governed in all respects by the {law}. The High Court of {state} at {city} shall have exclusive supervisory jurisdiction over matters arising from this Agreement.",
        ),
        (
            "18. FORCE MAJEURE",
            "Neither party shall be liable for failure or delay in performing its obligations if caused by acts of God, flood, earthquake, war, riot, civil commotion, pandemic, epidemic, or governmental decree beyond reasonable control, provided written notice is furnished within 5 days.",
        ),
        (
            "19. ASSIGNMENT & SUBCONTRACTING",
            "Neither party may assign, delegate, or subcontract its rights or obligations under this Agreement without the prior express written consent of the other party.",
        ),
        (
            "20. NOTICE & COMMUNICATION",
            "All formal legal notices under this Agreement shall be given in writing via registered post or courier to the registered office addresses specified in Clause 1, with a courtesy electronic mail copy.",
        ),
        (
            "21. SEVERABILITY",
            "If any provision of this Agreement is held to be invalid or unenforceable under Applicable Law, such provision shall be severed and the remaining provisions shall continue in full legal force and effect.",
        ),
        (
            "22. ENTIRE AGREEMENT & AMENDMENTS",
            "This Agreement supersedes all prior agreements, negotiations, and discussions between the parties and constitutes the entire understanding. No amendment shall be binding unless executed in writing by authorized signatories.",
        ),
        (
            "23. COUNTERPARTS & SIGNATURES",
            "This Agreement may be executed in counterparts and electronically via digital signatures pursuant to Section 5 of the Information Technology Act, 2000, each of which shall be deemed an original.",
        ),
    ]

    body = f"# {title}\n\n"
    for heading, text in clauses:
        body += f"## {heading}\n\n{text}\n\n"

    metadata = {
        "title": title,
        "category": category,
        "index": index,
        "party_1": party1,
        "party_2": party2,
        "effective_date": date,
        "city": city,
        "state": state,
        "has_uncapped_liability": has_uncapped_liability,
        "auto_renew": auto_renew,
        "arbitration_seat": arb_seat,
        "arbitration_venue": arb_venue,
        "governing_law": law,
        "clause_count": len(clauses),
    }

    return title, body, metadata


def build_all_contracts() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    all_index = []

    print(f"Generating synthetic contracts in {OUTPUT_DIR}...")
    for category in CATEGORIES:
        cat_dir = OUTPUT_DIR / category.lower()
        cat_dir.mkdir(parents=True, exist_ok=True)
        for i in range(1, 31):
            title, text, meta = generate_contract_text(category, i)
            file_name = f"{category.lower()}_contract_{i:02d}.txt"
            file_path = cat_dir / file_name
            file_path.write_text(text, encoding="utf-8")
            meta["file_path"] = str(file_path.relative_to(PROJECT_ROOT)).replace("\\", "/")
            meta["file_name"] = file_name
            all_index.append(meta)

    index_path = OUTPUT_DIR / "contracts_index.json"
    index_path.write_text(json.dumps(all_index, indent=2), encoding="utf-8")
    print(f"Successfully generated {len(all_index)} fake contracts across {len(CATEGORIES)} categories!")
    print(f"Index written to {index_path}")


if __name__ == "__main__":
    build_all_contracts()
