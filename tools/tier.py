"""Tier rules: which phones are low-end / midrange / flagship, per OEM.

The dump only knows model numbers and market names, so this is a curated map of
what those mean. Anything unmatched stays unlabelled rather than guessed: a CSV
row that says "unknown tier" is honest, a wrong tier is not.
"""
import re

# vendor -> {"low": [...], "mid": [...], "high": [...]}
RULES = {
    "samsung": {
        "low": [r"sm-a0\d", r"sm-a1\d", r"sm-a2\d", r"sm-m0\d", r"sm-m1\d",
                r"sm-e0\d", r"sm-e1\d", r"sm-e2\d", r"sm-g5\d", r"sm-f1\d",
                r"sm-a032", r"sm-t2\d", r"sm-x2\d", r"sm-p6[0-1]"],
        "mid": [r"sm-a3\d", r"sm-a5\d", r"sm-a7\d", r"sm-m2\d", r"sm-m3\d",
                r"sm-m5\d", r"sm-g7\d", r"sm-g9[89]", r"sm-e5\d", r"sm-f4\d",
                r"sm-t7\d", r"sm-x5\d", r"sm-p61", r"sm-a52", r"sm-a72"],
        "high": [r"sm-s\d", r"sm-n\d", r"sm-g9[0-7]", r"sm-g98", r"sm-f7\d",
                 r"sm-f9\d", r"sm-w\d", r"sm-t97", r"sm-x9\d", r"sm-p9\d",
                 r"galaxy z", r"galaxy s"],
    },
    "google": {
        "low": [r"pixel 4a", r"pixel 5a", r"pixel 6a", r"pixel 7a", r"pixel 8a",
                r"pixel 9a", r"pixel 10a"],
        "mid": [r"pixel [4-9](?!.*pro)", r"pixel 1[01](?!.*pro)", r"pixel tablet",
                r"pixel 6a", r"pixel 7a", r"pixel 8a", r"pixel 9a"],
        "high": [r"pixel .*pro", r"pixel fold", r"pixel 9 pro", r"pixel 10 pro",
                 r"pixel 11 pro"],
    },
    "motorola": {
        "low": [r"moto e", r"moto g0", r"moto g1[0-9]", r"moto g\(6\)", r"moto g\(7\)",
                r"moto g play", r"moto g - 2025", r"moto g power - 2026"],
        "mid": [r"moto g[2-9][0-9]", r"moto g stylus", r"moto g power", r"moto g 5g",
                r"moto g\(50\)", r"moto g\(100\)", r"moto g\(200\)", r"moto g\(60\)",
                r"moto g\(70\)", r"moto g\(80\)", r"moto g\(30\)", r"moto g\(40\)",
                r"motorola one", r"edge 20 lite", r"edge 30 neo", r"edge 50 fusion",
                r"edge \(2021\)", r"thinkphone"],
        "high": [r"edge .*(pro|ultra)", r"edge \(202[2-9]\)", r"edge 2023", r"edge 2024",
                 r"razr", r"moto z", r"moto x(?!4)"],
    },
    "nokia": {"low": [r"g10", r"g11", r"g20", r"g21", r"g22", r"t10", r"t20", r"t21", r"c[0-9]"],
              "mid": [r"g42", r"g50", r"g60", r"x10", r"x20", r"x30", r"xr20", r"xr21"],
              "high": []},
    "hmd": {"low": [r"arc", r"pulse", r"h1702v", r"n159v"],
            "mid": [r"skyline", r"fusion"], "high": []},
    "nothing": {"low": [r"a015"], "mid": [r"a142", r"a059", r"a024", r"a009"],
                "high": [r"a063", r"a065", r"a069"]},
    "fairphone": {"low": [r"fp3"], "mid": [r"fp4", r"fp5", r"fairphone 6"], "high": []},
    "lge": {"low": [], "mid": [r"lm-g910", r"lm-f100"], "high": [r"lm-v600", r"lm-g9"]},
    "sony": {"low": [r"pdx2[0-2]\d", r"xq-"], "mid": [r"pdx2[2-4]\d"], "high": [r"pdx2[4-9]\d"]},
    "lenovo": {"low": [r"tb[13]\d\d", r"tb2\d\d"], "mid": [r"tb3[2-7]\d", r"tb-q706"],
               "high": [r"tb-j716", r"tb-?q706z?"]},
    "asus": {"low": [r"asus_i00[1-6]", r"asus_i003"], "mid": [r"ai220[12]", r"ai2302", r"ai2501"],
             "high": [r"ai220[35]", r"ai220[0-9]_d", r"ai2203"]},
    "meizu": {"low": [r"note 1[0-9]", r"lucky"], "mid": [r"meizu 18x", r"meizu 20 inf"],
              "high": [r"meizu (18|20|21|17)", r"meizu 20 pro", r"meizu 21 pro"]},
    "vivo": {"low": [r"^v2[0-2]\d\d"], "mid": [r"^v2[3-6]\d\d"], "high": [r"^v[0-9]{4}a?$"]},
    "iqoo": {"low": [r"^i2[0-2]\d\d"], "mid": [r"^i2[0-3]\d\d"], "high": [r"^i2[2-9]\d\d", r"^i[0-9]{4}"]},
    "nubia": {"low": [], "mid": [r"nx721", r"nx711"], "high": [r"nx769", r"nx729", r"nx789", r"nx713", r"nx724", r"nx725"]},
    "tecno": {"low": [r"ck|ki|kj|k[lq]", r"^tecno"], "mid": [], "high": [r"phantom"]},
    "infinix": {"low": [r"x6\d{3}", r"infinix"], "mid": [r"note"], "high": [r"zero"]},
    "itel": {"low": [r"p\d{3}", r"itel"], "mid": [], "high": []},
    "camfone": {"low": [r"."], "mid": [], "high": []},
    "lava": {"low": [r"lxx|lzx", r"lava"], "mid": [], "high": []},
    "cubot": {"low": [r"."], "mid": [], "high": []},
    "doogee": {"low": [r"."], "mid": [], "high": []},
    "blackview": {"low": [r"."], "mid": [], "high": []},
    "oukitel": {"low": [r"."], "mid": [], "high": []},
    "oppo": {
        "low": [r"oppo a", r"\ba1[0-9]? \b", r"oppo k[0-9]$", r"cph1", r"cph2[0-1]"],
        "mid": [r"oppo reno", r"oppo f", r"oppo k1[0-9]", r"cph2[3-5]"],
        "high": [r"oppo find", r"cph24[0-9]", r"find n", r"pg[t-z]1"],
    },
    "oplus": {"low": [], "mid": [r"cph2[3-5]"], "high": [r"cph2[6-9]"]},
    "oneplus": {
        "low": [r"nord n[0-9]", r"nord ce [0-9] lite"],
        "mid": [r"nord", r"oneplus 8t", r"cph2[0-5]"],
        "high": [r"oneplus (8|9|10|11|12|13)", r"oneplus 9 rt", r"ace", r"ph[b-z]1", r"pja1"],
    },
    "realme": {
        "low": [r"realme c", r"rmx3[5-9]", r"q5"],
        "mid": [r"realme [0-9]+", r"realme 1[0-9]", r"rmx3[0-4]", r"rmx4"],
        "high": [r"realme gt", r"rmx5", r"rmp"],
    },
    "xiaomi": {
        "low": [r"redmi a", r"redmi 9", r"redmi 10a", r"redmi 12c", r"redmi 13c"],
        "mid": [r"redmi note", r"redmi [0-9]", r"xiaomi 1[1-2]t", r"civi", r"pad 5", r"pad 6"],
        "high": [r"mi (1[0-9]|mix)", r"xiaomi (1[2-9]|mix)", r"poco f", r"redmi k", r"pad 6 pro"],
    },
    "redmi": {
        "low": [r"redmi a", r"redmi 9", r"redmi 1[0-3]c?", r"^(22120|2406|2510|2106|2204)", r"8 \(2021\)"],
        "mid": [r"redmi note", r"redmi pad", r"redmi 1[0-9]", r"turbo"],
        "high": [r"redmi k", r"redmi k[0-9]0 ultra"],
    },
    "poco": {
        "low": [r"poco c", r"^(2106|2204|2212)"],
        "mid": [r"poco x", r"poco m", r"redmi note"],
        "high": [r"poco f", r"poco x6 pro"],
    },
    "honor": {"low": [r"x[0-9]", r"play"], "mid": [r"[5-9][0-9]"], "high": [r"magic"]},
    "huawei": {"low": [r"nova [0-9]{1,2}[is]?$", r"y[0-9]"], "mid": [r"nova"], "high": [r"p[0-9]{2}", r"mate"]},
}


def classify(vendor, market, model):
    """low / mid / high, or '' when the strings say nothing usable."""
    text = f"{market or ''} {model or ''}".lower().strip()
    if not text.strip():
        return ""
    rules = RULES.get(vendor)
    if not rules:
        return ""
    for tier in ("high", "mid", "low"):
        for pat in rules.get(tier, []):
            if re.search(pat, text):
                return tier
    return ""
