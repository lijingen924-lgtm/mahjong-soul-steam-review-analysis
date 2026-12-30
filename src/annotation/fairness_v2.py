"""Chinese Steam review triage. These are retrieval cues, never facts about the game."""

import re
import unicodedata
from typing import NamedTuple


class Screen(NamedTuple):
    tier: str
    cues: tuple[str, ...]
    exclusions: tuple[str, ...]


def normalize(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text or "").lower())


AGENT = r"(?:系统|发牌(?:姬|员|机|鸡)|猫粮|雀魂|官方|运营|后台|算法)"
PAY = r"(?:充钱|充值|氪金|氪佬|零氪|不氪|氪了|氪得|氪的|充过钱|充了钱|月卡|白嫖)"
OUTCOME = r"(?:好牌|胡牌|和牌|能胡|能和|能赢|更好胡|赢牌|送分|起手|炮牌|役满|自摸|恶调|牌运|胜率|牌给的|给你赢)"
GACHA = r"抽卡|卡池|抽奖|抽人物|抽角色|保底|出货|皮肤|十连"
LINK = r"才|就给|就是|就能|就不|必|更|越|容易|决定|影响|提高|降低|优势|有利|有钱|全靠|才给|给有|都能|不配|送分|改变"
DENIAL = (
    r"不(?:认为|相信|信|觉得|存在|可能|是|会|承认)|没(?:有)?(?:什么|所谓的)?"
    r"(?:系统|人|证据|理由|发现|觉得|在)?(?:会|有|故意|在)?(?:控|做局|操|针对|干预|安排|影响|给好牌)"
    r"|无关|不存在|瞎说|纯属谣言|造谣|别再说|并非|谈不上|不会影响|不影响|没关系|无稽之谈|毫无根据|没(?:有)?证据|是谣言|没见过.{0,4}控牌"
)
DIRECT = {
    "control": r"控(?:制)?(?:你|我|他|玩家|人)?的?(?:牌(?:运)?|胜率|分数)|控分|操(?:纵|控)(?:牌|输赢|对局|胜率)|暗改(?:牌|胜率)|做局|(?:胜负|输赢).{0,5}(?:内定|定好|安排好)",
    "target": AGENT
    + r".{0,7}(?:针对|安排|制裁|故意(?:让|给|发|调|搞)|操纵|操控|干预|做牌|搞你|搞我|搞人|调发牌)",
    "directed_streak": AGENT
    + r"(?:一直|总是|故意|专门|开始|给我|对我|给你|对你|在|疯狂|必){1,4}恶调",
    "wall": r"(?:牌山|发牌|摸牌).{0,6}(?:并不随机|不随机|内定|不公平|有问题|造假|被操控|动手脚)|(?:不信|不相信|不觉得).{0,7}(?:随机发牌|发牌是随机|牌山是随机)|(?:随机发牌|牌山是随机|发牌是随机).{0,7}(?:不信|不相信)",
}
CONTEXT = {
    "streak": r"恶调",
    "other_claim": r"搞牌|脚本发牌|牌谱造假|杀熟|黑箱|不公正|不公平|牌山.{0,8}(?:有毒|恶心|不正常|针对)",
    "promotion": r"(升段|晋级|降段|掉段).{0,10}(?:炮张|恶调|安排|针对|烂牌|坏牌|连败|吃四)",
    "draw_after_riichi": r"(?:对面|别人|他家|别家|人家|其他人).{0,6}立直.{0,12}(?:进|来|摸|给|发).{0,5}(?:炮张|铳张|炮牌|危险牌)",
    "asymmetric_draw": r"(?:发牌|发的牌|听牌|听了牌|发到).{0,12}(?:必是炮牌|给别人点炮|发铳张|给炮张)",
    "fairness_question": r"(?:发牌|牌山|匹配).{0,8}(?:公平吗|合理吗|有猫腻)|(?:怀疑|感觉).{0,5}不公平",
}


def detect(text):
    parts = re.split(
        r"[。！？!?;；\n]|但是|然而|不过|可是",
        unicodedata.normalize("NFKC", text or "").lower(),
    )
    direct, context, excluded = set(), set(), set()
    for part in parts:
        s = normalize(part)
        for match in re.finditer(r"[^,，]+", s):
            clause = match.group()
            prefix = s[max(0, match.start() - 8) : match.start()]
            hits = {k for k, p in DIRECT.items() if re.search(p, clause)}
            weak = {k for k, p in CONTEXT.items() if re.search(p, clause)}
            if re.search(
                PAY + r".{0,12}" + OUTCOME + "|" + OUTCOME + r".{0,10}" + PAY, clause
            ):
                if re.search(GACHA, clause):
                    excluded.add("gacha_context")
                elif re.search(LINK, clause):
                    hits.add("payment_link")
                else:
                    weak.add("payment_ambiguous")
            if not (hits or weak):
                continue
            denied = re.search(DENIAL, clause) or re.search(
                r"(?:控牌|做局|控制胜率).{0,3}(?:我不信|是假的)", clause
            )
            if re.search(
                r"^,(?:我)?(?:不信|不相信|觉得是假的|没证据)$", s[match.end() :]
            ):
                excluded.add("denial")
                continue
            if denied and not (
                "wall" in hits
                and re.search(
                    r"(?:不信|不相信|不觉得).{0,7}(?:随机发牌|发牌是随机|牌山是随机)|(?:随机发牌|牌山是随机|发牌是随机).{0,7}(?:不信|不相信)",
                    clause,
                )
            ):
                excluded.add("denial")
                continue
            if re.search(GACHA, clause) and not re.search(
                r"牌山|发牌|胜率|胡牌|放铳|起手", clause
            ):
                excluded.add("gacha_context")
                continue
            if re.search(
                r"都说|有人说|听说|别人说|据说|他们说|评论说|评论里说", clause
            ) or re.search(r"有人说,$", prefix):
                context.add("reported_speech")
                continue
            if hits and re.search(r"是否|有没有|会不会|到底有没|真的.{0,4}吗", clause):
                context.add("question")
                continue
            if "control" in hits and re.search(
                r"自己控牌|学会控牌|控牌技巧|控牌技术", clause
            ):
                hits.remove("control")
                excluded.add("skill")
            direct.update(hits)
            context.update(weak)
    return Screen(
        "strict" if direct else "review" if context else "none",
        tuple(sorted(direct | context)),
        tuple(sorted(excluded)),
    )
