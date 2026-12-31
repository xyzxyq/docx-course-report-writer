"""Recognize common Chinese layout instructions without treating them as markup."""
import re
import unicodedata

SIZES = {"初号": 42, "小初": 36, "一号": 26, "小一": 24, "二号": 22, "小二": 18,
         "三号": 16, "小三": 15, "四号": 14, "小四": 12, "五号": 10.5, "小五": 9,
         "六号": 7.5, "小六": 6.5}
FONTS = ("微软雅黑", "思源宋体", "思源黑体", "华文中宋", "华文楷体", "华文仿宋", "仿宋_GB2312",
         "楷体_GB2312", "方正小标宋简体", "仿宋", "宋体", "黑体", "楷体", "等线", "苹方")
ROLES = {"正文": "body", "标题": "h1", "一级标题": "h1", "章标题": "h1", "二级标题": "h2",
         "三级标题": "h3", "封面标题": "", "封面": "", "图题": "", "表题": "", "页眉": "", "页脚": "", "图注": ""}
NUMBER = r"(\d{1,3}(?:\.\d{1,2})?)"


def layout_rules(requirements="", layout=""):
    """Only explicit overrides. The editable layout field takes precedence over the brief."""
    rules = {}
    for dedicated, raw in ((False, requirements), (True, layout)):
        if not isinstance(raw, str) or len(raw) > (1200 if dedicated else 12000):
            raise ValueError("请检查版式要求的文字和长度")
        text = unicodedata.normalize("NFKC", raw)
        role = "body"
        named = False
        for part in re.split("(" + "|".join(ROLES) + r"|[。;\n])", text):
            if part in ROLES or part in ("。", ";", "\n"):
                role = ROLES.get(part, "body")
                named = part in ROLES
                continue
            if not role:
                continue
            fmt = {}
            for font in re.finditer("|".join(FONTS), part):
                if not re.search(r"(?:不要|不用|禁用|避免|不使用)\s*$", part[:font.start()]):
                    fmt["font"] = font[0]
            size = re.search("|".join(SIZES), part)
            if size and (dedicated or named or fmt or part.strip() in SIZES or re.search("字号|字体|排版", part)):
                fmt["size"] = SIZES[size[0]]
            for points in re.finditer(NUMBER + r"\s*(?:pt|磅)", part, re.I):
                if (not re.search(r"(行间?距|固定值?|段前|段后)\s*[:为]?\s*$", part[:points.start()])
                        and not re.match(r"\s*行间?距", part[points.end():]) and 6 <= float(points[1]) <= 48):
                    fmt["size"] = float(points[1])
            if fmt:
                rules.setdefault(role, {}).update(fmt)
        text = text.replace("行间距", "行距").replace("单倍行距", "1倍行距").replace("双倍行距", "2倍行距")
        for match in re.finditer(r"行距\s*[:为]?\s*(?:固定值?)?\s*" + NUMBER + r"\s*(磅|pt|倍)?|" +
                                 NUMBER + r"\s*(磅|pt|倍)\s*行距", text, re.I):
            value = float(match[1] or match[3])
            unit = match[2] or match[4] or "倍"
            if (unit == "倍" and 1 <= value <= 3) or (unit != "倍" and 8 <= value <= 72):
                rules["line"] = value
        for match in re.finditer(r"首行(?:缩进|空)\s*[:为]?\s*([零一二两三四0-4])(?![\d.])", text):
            digit = match[1].replace("两", "二")
            rules["indent"] = int(digit) if digit.isdigit() else "零一二三四".index(digit)
        for match in re.finditer(r"(?:(?<![上下左右])页边距|四边|上下左右)\s*(?:均为|为|:)?\s*" + NUMBER +
                                 r"\s*(厘米|cm|毫米|mm)", text, re.I):
            cm = float(match[1]) / (10 if match[2].lower() in ("毫米", "mm") else 1)
            if .5 <= cm <= 5:
                rules["margin"] = cm
    return rules
