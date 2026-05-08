"""
字词纠错插件
检测错别字、多字、少字、形近字、音近字等
使用规则引擎 + 词典，规则从数据库加载
"""
import re
from typing import Optional

from app.core.logging import get_logger
from app.models.models import IssueCategory, IssueSeverity
from app.services.pipeline import BasePlugin, ProofreadContext, ProofreadIssueDTO
from app.services.rule_service import rule_service

logger = get_logger(__name__)

DEFAULT_TYPOS: dict[str, str] = {
    "的地得": "",
    "错施": "措施",
    "以经": "已经",
    "在座": "在座",
    "报复": "抱负",
    "必竟": "毕竟",
    "按装": "安装",
    "按排": "安排",
    "报歉": "抱歉",
    "暴乱": "暴乱",
    "辩析": "辨析",
    "别致": "别致",
    "不记其数": "不计其数",
    "部署": "部署",
    "残无人道": "惨无人道",
    "侧隐之心": "恻隐之心",
    "成功人仕": "成功人士",
    "穿流不息": "川流不息",
    "串插": "穿插",
    "促不及防": "猝不及防",
    "大才小用": "大材小用",
    "大名顶顶": "大名鼎鼎",
    "单一": "单一",
    "得陇望属": "得陇望蜀",
    "调以轻心": "掉以轻心",
    "迭宕": "跌宕",
    "独挡一面": "独当一面",
    "发奋图强": "发愤图强",
    "翻然悔悟": "幡然悔悟",
    "防碍": "妨碍",
    "纷至踏来": "纷至沓来",
    "蜂涌而至": "蜂拥而至",
    "负荆请罪": "负荆请罪",
    "甘败下风": "甘拜下风",
    "感概": "感慨",
    "功亏一匮": "功亏一篑",
    "鬼计多端": "诡计多端",
    "好高鹜远": "好高骛远",
    "和霭": "和蔼",
    "哄堂大笑": "哄堂大笑",
    "侯车室": "候车室",
    "厚颜无耻": "厚颜无耻",
    "荒缪": "荒谬",
    "既往不咎": "既往不咎",
    "记忆尤新": "记忆犹新",
    "坚如盘石": "坚如磐石",
    "娇揉造作": "矫揉造作",
    "金榜提名": "金榜题名",
    "精兵减政": "精兵简政",
    "精萃": "精粹",
    "竟报": "竞报",
    "竟然有序": "井然有序",
    "举至若轻": "举重若轻",
    "老生长谈": "老生常谈",
    "厉害": "厉害",
    "伶牙利齿": "伶牙俐齿",
    "留恋忘返": "流连忘返",
    "漫不经心": "漫不经心",
    "貌和神离": "貌合神离",
    "名幅其实": "名副其实",
    "莫明其妙": "莫名其妙",
    "默守成规": "墨守成规",
    "谋取暴利": "牟取暴利",
    "呕心沥血": "呕心沥血",
    "迫不急待": "迫不及待",
    "破斧沉舟": "破釜沉舟",
    "其貌不洋": "其貌不扬",
    "磬竹难书": "罄竹难书",
    "轻歌慢舞": "轻歌曼舞",
    "融汇贯通": "融会贯通",
    "入场卷": "入场券",
    "三翻五次": "三番五次",
    "山青水秀": "山清水秀",
    "声名雀起": "声名鹊起",
    "世外桃园": "世外桃源",
    "首曲一指": "首屈一指",
    "水龙头": "水龙头",
    "所向披糜": "所向披靡",
    "谈笑风声": "谈笑风生",
    "提纲挈领": "提纲挈领",
    "推心至腹": "推心置腹",
    "委屈求全": "委曲求全",
    "蔚然成风": "蔚然成风",
    "沤心沥血": "呕心沥血",
    "文过是非": "文过饰非",
    "无耻滥言": "无耻谰言",
    "无坚不催": "无坚不摧",
    "消声匿迹": "销声匿迹",
    "心浮气燥": "心浮气躁",
    "兴兴向荣": "欣欣向荣",
    "虚情假意": "虚情假意",
    "寻序渐进": "循序渐进",
    "烟消雾散": "烟消云散",
    "一愁莫展": "一筹莫展",
    "一股作气": "一鼓作气",
    "一如继往": "一如既往",
    "遗笑大方": "贻笑大方",
    "以身作责": "以身作则",
    "英雄倍出": "英雄辈出",
    "永保青春": "永葆青春",
    "优柔寡段": "优柔寡断",
    "语无伦次": "语无伦次",
    "源远流常": "源远流长",
    "张灯结采": "张灯结彩",
    "针贬": "针砭",
    "震憾": "震撼",
    "蒸蒸日上": "蒸蒸日上",
    "执迷不误": "执迷不悟",
    "仗义直言": "仗义执言",
    "直接了当": "直截了当",
    "中流砥柱": "中流砥柱",
    "装模做样": "装模作样",
    "自力更生": "自力更生",
    "走头无路": "走投无路",
}

DEFAULT_TYPOS = {k: v for k, v in DEFAULT_TYPOS.items() if k != v}

DEFAULT_DE_PATTERNS = [
    (r"(\w)的(\w{1,4}了)", r"\1地\2", "动词前应使用'地'"),
    (r"(高兴|快速|认真|仔细|慢慢|轻轻|悄悄|静静)的(\w)", r"\1地\2", "副词修饰动词应使用'地'"),
]

DEFAULT_REPEAT_WHITELIST = "哈嘻呵嘿啊吧嗯哦唔呜嘎咯"


class TypoPlugin(BasePlugin):
    """字词纠错插件"""

    name = "typo"
    display_name = "字词纠错"
    description = "检测错别字、多字、少字、形近字、音近字等常见字词错误"
    category = "traditional"
    version = "2.0.0"

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.typo_dict: dict[str, str] = {}
        self.de_patterns: list[tuple[str, str, str]] = []
        self.repeat_whitelist: str = ""

    async def initialize(self) -> None:
        """从数据库加载规则"""
        self._load_typo_dict()
        self._load_de_patterns()
        self._load_repeat_whitelist()

        custom = self.config.get("custom_dict", {})
        if isinstance(custom, dict):
            self.typo_dict.update(custom)

        logger.info(
            f"字词纠错插件初始化完成: 错别字{len(self.typo_dict)}条, "
            f"地得规则{len(self.de_patterns)}条, "
            f"重复白名单{len(self.repeat_whitelist)}字符"
        )

    def _load_typo_dict(self) -> None:
        """加载错别字词典"""
        rules = rule_service.get_rules_by_plugin("typo", "typo_dict")
        if rules:
            self.typo_dict = {r.pattern: r.replacement for r in rules if r.replacement}
        else:
            self.typo_dict = DEFAULT_TYPOS.copy()

    def _load_de_patterns(self) -> None:
        """加载的地得规则"""
        rules = rule_service.get_rules_by_plugin("typo", "de_pattern")
        if rules:
            self.de_patterns = [
                (r.pattern, r.replacement, r.description or "")
                for r in rules
                if r.replacement
            ]
        else:
            self.de_patterns = DEFAULT_DE_PATTERNS.copy()

    def _load_repeat_whitelist(self) -> None:
        """加载重复字符白名单"""
        rules = rule_service.get_rules_by_plugin("typo", "repeat_whitelist")
        if rules:
            chars = [r.pattern for r in rules]
            self.repeat_whitelist = "".join(chars)
        else:
            self.repeat_whitelist = DEFAULT_REPEAT_WHITELIST

    async def proofread(self, context: ProofreadContext) -> list[ProofreadIssueDTO]:
        """执行字词纠错"""
        issues: list[ProofreadIssueDTO] = []
        text = context.text

        for wrong, correct in self.typo_dict.items():
            start = 0
            while True:
                pos = text.find(wrong, start)
                if pos == -1:
                    break

                ctx_start = max(0, pos - 10)
                ctx_end = min(len(text), pos + len(wrong) + 10)
                ctx = text[ctx_start:ctx_end]

                line_num = text[:pos].count("\n") + 1

                issues.append(
                    ProofreadIssueDTO(
                        category=IssueCategory.TYPO,
                        severity=IssueSeverity.ERROR,
                        original_text=wrong,
                        suggested_text=correct,
                        description=f"疑似错别字：'{wrong}'应为'{correct}'",
                        position_start=pos,
                        position_end=pos + len(wrong),
                        line_number=line_num,
                        context=ctx,
                        rule_id=f"typo_dict_{wrong}",
                        confidence=0.9,
                    )
                )
                start = pos + len(wrong)

        for pattern, replacement, desc in self.de_patterns:
            for match in re.finditer(pattern, text):
                pos = match.start()
                line_num = text[:pos].count("\n") + 1
                ctx_start = max(0, pos - 10)
                ctx_end = min(len(text), match.end() + 10)

                issues.append(
                    ProofreadIssueDTO(
                        category=IssueCategory.TYPO,
                        severity=IssueSeverity.WARNING,
                        original_text=match.group(),
                        suggested_text=re.sub(pattern, replacement, match.group()),
                        description=f"'的地得'用法疑似有误：{desc}",
                        position_start=pos,
                        position_end=match.end(),
                        line_number=line_num,
                        context=text[ctx_start:ctx_end],
                        rule_id="typo_de_usage",
                        confidence=0.7,
                    )
                )

        repeat_pattern = re.compile(r"([\u4e00-\u9fa5])\1{2,}")
        for match in repeat_pattern.finditer(text):
            char = match.group(1)
            count = len(match.group())
            if char in self.repeat_whitelist:
                continue
            pos = match.start()
            line_num = text[:pos].count("\n") + 1
            issues.append(
                ProofreadIssueDTO(
                    category=IssueCategory.TYPO,
                    severity=IssueSeverity.WARNING,
                    original_text=match.group(),
                    suggested_text=char * 2 if count > 2 else char,
                    description=f"字符'{char}'连续重复 {count} 次，可能为输入错误",
                    position_start=pos,
                    position_end=match.end(),
                    line_number=line_num,
                    context=text[max(0, pos - 10) : min(len(text), match.end() + 10)],
                    rule_id="typo_repeat_char",
                    confidence=0.6,
                )
            )

        logger.info(f"字词纠错完成，发现 {len(issues)} 个问题")
        return issues
