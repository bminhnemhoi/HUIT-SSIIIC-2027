"""Tên thuốc hay gặp trong tin, dạng gấp, viết thành mẫu regex. Một bảng cho cả ``settled``, ``needs`` và ``medicine``.

``VITAL_NAMES``: thiếu vài giờ tới vài ngày là nguy tới tính mạng. ``OTHER_NAMES``: cần trong vài giờ tới vài ngày.
Bảng chỉ để đọc tin, không phải chỉ định y khoa. Thêm tên thì thêm một ca ở ``tests/test_medicine.py``.
"""

INSULIN = r"insulin\w*|isulin\w*|lantus|toujeo|tresiba|levemir|mixtard|novomix|novorapid|actrapid|insulatard|humalog|humulin|apidra|ryzodeg|scilin|basaglar|nph"
EPILEPSY = r"depakin\w*|de ?pa ?kin|tegretol|phenobarbital|carbamazepin\w*|keppra|trileptal|topamax|lamictal|gardenal|levetiracetam|valpro\w*|phenytoin"
HEART = r"nitroglycerin\w*|nitromint|sintrom|acenocoumarol|xarelto|rivaroxaban|eliquis|apixaban|plavix|clopidogrel|brilinta|ticagrelor|warfarin|pradaxa|cordarone|amiodaron\w*|digoxin|entresto"
ASTHMA = r"ventolin|salbutamol|seretide|symbicort|berodual|pulmicort|combivent|spiriva|bricanyl"
REJECTION = r"prograf|cellcept|tacrolimus|cyclosporin\w*|neoral|advagraf|myfortic"
# dùng cho cả tim lẫn huyết áp: chỉ là thuốc sống còn khi tin nói người bệnh bị tim
HEART_OR_PRESSURE = r"concor|bisoprolol|betaloc|metoprolol|vastarel|furosemid\w*|lasix|aspirin"
LONG_TERM = (
    r"metformin|glucophage|diamicron|gliclazid\w*|amlodipin\w*|amlor|losartan|coversyl|perindopril|lipitor|crestor|risperdal|olanzapin\w*"
    r"|zoloft|levothyrox\w*|madopar|arv|mestinon|hydrocortison\w*|prednisolon\w*|medrol|tenofovir"
)
COMMON = r"oresol|povidine?|betadine?|panadol|efferalgan|paracetamol|hapacol|decolgen|tiffy|colchicin\w*|si ?ro|morphin\w*|telfast|nexium|gaviscon|augmentin|seduxen"
VITAL_NAMES = f"{INSULIN}|{EPILEPSY}|{HEART}|{ASTHMA}|{REJECTION}"
OTHER_NAMES = f"{HEART_OR_PRESSURE}|{LONG_TERM}|{COMMON}"

__all__ = [
    "ASTHMA",
    "COMMON",
    "EPILEPSY",
    "HEART",
    "HEART_OR_PRESSURE",
    "INSULIN",
    "LONG_TERM",
    "OTHER_NAMES",
    "REJECTION",
    "VITAL_NAMES",
]
