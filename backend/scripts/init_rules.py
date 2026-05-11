"""
数据库规则初始化脚本
将默认规则导入各插件独立表
"""
import asyncio
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.plugins.typo import TypoRule
from app.models.plugins.political import PoliticalRule, PoliticalPrompt
from app.models.plugins.grammar import GrammarRule
from app.models.plugins.punctuation import PunctuationRule
from app.models.plugins.collocation import CollocationRule, CollocationPrompt
from app.models.plugins.ideology import IdeologyPrompt
from app.models.plugins.knowledge import KnowledgePrompt
from app.models.plugins.sensitive_word import SensitiveWord

logger = get_logger(__name__)

DEFAULT_TYPOS = {
    "错施": "措施",
    "以经": "已经",
    "报复": "抱负",
    "必竟": "毕竟",
    "按装": "安装",
    "按排": "安排",
    "报歉": "抱歉",
    "辩析": "辨析",
    "不记其数": "不计其数",
    "残无人道": "惨无人道",
    "侧隐之心": "恻隐之心",
    "成功人仕": "成功人士",
    "穿流不息": "川流不息",
    "串插": "穿插",
    "促不及防": "猝不及防",
    "大才小用": "大材小用",
    "大名顶顶": "大名鼎鼎",
    "得陇望属": "得陇望蜀",
    "调以轻心": "掉以轻心",
    "迭宕": "跌宕",
    "独挡一面": "独当一面",
    "发奋图强": "发愤图强",
    "翻然悔悟": "幡然悔悟",
    "防碍": "妨碍",
    "纷至踏来": "纷至沓来",
    "蜂涌而至": "蜂拥而至",
    "甘败下风": "甘拜下风",
    "感概": "感慨",
    "功亏一匮": "功亏一篑",
    "鬼计多端": "诡计多端",
    "好高鹜远": "好高骛远",
    "和霭": "和蔼",
    "侯车室": "候车室",
    "荒缪": "荒谬",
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
    "伶牙利齿": "伶牙俐齿",
    "留恋忘返": "流连忘返",
    "貌和神离": "貌合神离",
    "名幅其实": "名副其实",
    "莫明其妙": "莫名其妙",
    "默守成规": "墨守成规",
    "谋取暴利": "牟取暴利",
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
    "所向披糜": "所向披靡",
    "谈笑风声": "谈笑风生",
    "推心至腹": "推心置腹",
    "委屈求全": "委曲求全",
    "沤心沥血": "呕心沥血",
    "文过是非": "文过饰非",
    "无耻滥言": "无耻谰言",
    "无坚不催": "无坚不摧",
    "消声匿迹": "销声匿迹",
    "心浮气燥": "心浮气躁",
    "兴兴向荣": "欣欣向荣",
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
    "源远流常": "源远流长",
    "张灯结采": "张灯结彩",
    "针贬": "针砭",
    "震憾": "震撼",
    "执迷不误": "执迷不悟",
    "仗义直言": "仗义执言",
    "直接了当": "直截了当",
    "装模做样": "装模作样",
    "走头无路": "走投无路",
}

DEFAULT_POLITICAL_RULES = [
    {"pattern": "一党专政", "replacement": "长期执政", "description": "政治表述不当或敏感", "severity": "error", "confidence": 0.98},
    {"pattern": "台湾国", "replacement": "中国台湾", "description": "涉台表述不当", "severity": "error", "confidence": 0.98},
    {"pattern": "台湾总统", "replacement": "台湾地区领导人", "description": "涉台表述不当", "severity": "error", "confidence": 0.98},
    {"pattern": "台湾政府", "replacement": "台湾当局", "description": "涉台表述不当", "severity": "error", "confidence": 0.95},
    {"pattern": "中华民国", "replacement": None, "description": "涉及'中华民国'表述", "severity": "warning", "confidence": 0.8},
    {"pattern": "两个中国", "replacement": None, "description": "涉及'两个中国'敏感表述", "severity": "error", "confidence": 0.95},
    {"pattern": "一中一台", "replacement": None, "description": "涉及'一中一台'敏感表述", "severity": "error", "confidence": 0.95},
    {"pattern": "西藏独立", "replacement": None, "description": "涉及西藏问题敏感表述", "severity": "error", "confidence": 0.95},
    {"pattern": "新疆独立", "replacement": None, "description": "涉及新疆问题敏感表述", "severity": "error", "confidence": 0.95},
    {"pattern": "香港独立", "replacement": None, "description": "涉及香港问题敏感表述", "severity": "error", "confidence": 0.95},
    {"pattern": "法轮功", "replacement": None, "description": "涉及邪教组织敏感表述", "severity": "warning", "confidence": 0.9},
    {"pattern": "中国大陆和台湾", "replacement": "大陆和台湾", "description": "并列表述不当", "severity": "warning", "confidence": 0.85},
    {"pattern": "内地和台湾", "replacement": "大陆和台湾", "description": "应使用'大陆和台湾'", "severity": "warning", "confidence": 0.8},
    {"pattern": "大陆和香港", "replacement": "内地和香港", "description": "涉港表述应使用'内地和香港'", "severity": "warning", "confidence": 0.85},
]

DEFAULT_INSTITUTION_NAMES = {
    "国务院办公室": "国务院办公厅",
    "全国人大常委": "全国人大常委会",
    "政治协商会议": "中国人民政治协商会议",
    "最高检察院": "最高人民检察院",
    "最高法院": "最高人民法院",
}

DEFAULT_COLLOCATION_ERRORS = {
    "落实执行": ("贯彻落实", "'落实'与'执行'语义重复"),
    "任务艰苦": ("任务艰巨", "'艰巨'修饰任务"),
    "完善和健全": ("健全和完善", "固定搭配"),
    "制订规划": ("制定规划", "'制订'用于具体文件"),
    "制定方案": ("制订方案", "'制定'用于抽象方案"),
    "建立观念": ("树立观念", "'观念'应与'树立'搭配"),
    "履行任务": ("执行任务", "'任务'应与'执行'搭配"),
    "执行职责": ("履行职责", "'职责'应与'履行'搭配"),
    "发挥功能": ("发挥作用", "'发挥'搭配'作用'"),
    "守住底线": ("坚守底线", "标准表述"),
    "展开活动": ("开展活动", "标准用法"),
}

DEFAULT_GRAMMAR_WORD_ORDER = [
    (r"避免不再", "避免再次", "双重否定使用不当", 0.9),
    (r"防止不要", "防止", "'防止'与'不要'语义重复", 0.9),
    (r"切忌不要", "切忌", "'切忌'本身含有'不要'之意", 0.95),
    (r"严禁不得", "严禁", "'严禁'与'不得'语义重复", 0.9),
    (r"大约.*左右", None, "'大约'与'左右'语义重复", 0.8),
    (r"非常.*极了", None, "'非常'与'极了'程度副词重复", 0.8),
]

DEFAULT_GRAMMAR_INCOMPLETE = [
    (r"通过.*使.*使", None, "多余的'使'字", 0.7),
    (r"经过.*使得", None, "可能缺少主语", 0.6),
]

DEFAULT_PUNCTUATION_MAPPING = {
    ",": "，",
    ".": "。",
    "?": "？",
    "!": "！",
    ":": "：",
    ";": "；",
    "(": "（",
    ")": "）",
    "[": "【",
    "]": "】",
}

DEFAULT_SENSITIVE_WORDS = {
    "violence": ["暴力袭击", "恐怖袭击", "炸弹制作", "枪支制造"],
    "advertising": ["免费领取", "点击领取", "扫码领取", "限时优惠", "仅限今天", "加微信", "加QQ", "代开发票"],
    "prohibited": ["代孕", "枪支买卖", "毒品交易"],
}

DEFAULT_POLITICAL_PROMPT = """你是一位专业的中文政治文稿校对专家，专注于政治性差错检测。

你需要检查文本中以下类型的政治性问题：
1. 涉台表述：是否存在不当的涉台表述（如"台湾总统""台湾国"等）
2. 领导人信息：领导人姓名、职务、排序是否正确
3. 机构名称：国家机关、政府部门名称是否正确、完整
4. 政策表述：重大政策方针的表述是否准确
5. 历史事件：涉及政治历史事件的表述是否准确
6. 涉外表述：涉及外国政府、国际组织的表述是否规范

请以 JSON 格式返回检测结果：
{
    "issues": [
        {
            "original_text": "问题文本",
            "suggested_text": "建议修改文本（如适用）",
            "description": "问题说明",
            "severity": "error/warning",
            "sub_type": "taiwan/leader/institution/policy/history/foreign",
            "confidence": 0.0-1.0
        }
    ]
}

如果没有发现问题，返回 {"issues": []}

重要提醒：
- 政治性错误通常严重程度较高，请谨慎判断
- 对于涉台、涉疆、涉藏、涉港问题要特别敏感
- 领导人排名顺序应按照官方排序"""
"""你是一位专业的中文政治文稿校对专家..."""

DEFAULT_IDEOLOGY_PROMPT = """你是一位专业的中文文稿审核专家，专注于意识形态风险识别。

你需要识别文本中以下类型的意识形态风险：
1. 主权争议：涉及领土、领海、领空主权争议的不当表述
2. 宗教敏感：涉及宗教信仰、宗教活动的不当或敏感表述
3. 民族问题：涉及民族关系、少数民族政策的不当表述
4. 历史虚无主义：否定历史事实、歪曲历史的表述
5. 意识形态渗透：可能涉及西方意识形态渗透的内容
6. 社会敏感：涉及社会稳定、群体事件等敏感话题

请以 JSON 格式返回检测结果：
{
    "issues": [
        {
            "original_text": "风险文本片段",
            "description": "风险说明",
            "severity": "error/warning/info",
            "sub_type": "sovereignty/religion/ethnicity/history/infiltration/social",
            "risk_level": "high/medium/low",
            "suggestion": "处理建议",
            "confidence": 0.0-1.0
        }
    ]
}

如果没有发现问题，返回 {"issues": []}

重要提醒：
- 意识形态问题需要谨慎判断，避免过度报警
- 区分客观描述和立场表达
- 对于学术讨论中的引用应适当放宽
- 标注风险等级方便人工复核"""

DEFAULT_COLLOCATION_PROMPT = """你是一位专业的中文公文校对专家，专注于固定搭配审核。

你需要检查文本中以下类型的搭配问题：
1. 政治术语搭配：党政公文中的标准搭配用法
2. 专业术语搭配：各领域的专业术语标准用法
3. 法律术语搭配：法律文件中的标准用法
4. 动宾搭配：动词与宾语的搭配是否得当
5. 固定短语：约定俗成的固定短语是否使用正确

请以 JSON 格式返回检测结果：
{
    "issues": [
        {
            "original_text": "错误的搭配文本",
            "suggested_text": "正确的搭配文本",
            "description": "搭配错误说明",
            "severity": "error/warning",
            "confidence": 0.0-1.0
        }
    ]
}

如果没有发现问题，返回 {"issues": []}

注意：只报告搭配问题，不要报告其他类型的语法或知识错误。"""

DEFAULT_KNOWLEDGE_PROMPT = """你是一位专业的中文文档校对专家，专注于知识性错误检测。

你需要检查文本中以下类型的知识性错误：
1. 事实错误：历史事件日期错误、科学常识错误、地理信息错误等
2. 人名/地名错误：错误的人名、地名、机构名称等
3. 数据错误：明显不合理的数字、统计数据等
4. 术语错误：专业术语使用不当或错误
5. 逻辑矛盾：上下文中存在的逻辑矛盾
6. 成语/典故误用：成语使用语境不当或含义理解错误

请以 JSON 格式返回检测结果，格式如下：
{
    "issues": [
        {
            "original_text": "原始文本片段",
            "suggested_text": "建议修改后的文本（如果有）",
            "description": "问题描述",
            "severity": "error/warning/info",
            "sub_type": "fact/name/data/terminology/logic/idiom",
            "confidence": 0.0-1.0
        }
    ]
}

如果没有发现问题，返回 {"issues": []}

注意：
- 只报告确定的知识性错误，不要报告语法或标点问题
- 对于不确定的问题，使用较低的 confidence 值
- description 中要说明为什么是错误的，以及正确信息是什么"""


async def init_rules():
    """初始化规则数据到各独立表"""
    with SessionLocal() as session:
        # typo_rules
        existing = session.execute(select(TypoRule.pattern)).fetchall()
        existing_patterns = {r[0] for r in existing}
        
        typo_rules = []
        for wrong, correct in DEFAULT_TYPOS.items():
            if wrong not in existing_patterns:
                typo_rules.append(TypoRule(
                    rule_type="typo_dict",
                    pattern=wrong,
                    replacement=correct,
                    description=f"疑似错别字：'{wrong}'应为'{correct}'",
                    severity="error",
                    confidence=0.9,
                ))
        
        de_patterns = [
            (r"(\w)的(\w{1,4}了)", r"\1地\2", "动词前应使用'地'"),
            (r"(高兴|快速|认真|仔细|慢慢|轻轻|悄悄|静静)的(\w)", r"\1地\2", "副词修饰动词应使用'地'"),
        ]
        for pattern, replacement, desc in de_patterns:
            if pattern not in existing_patterns:
                typo_rules.append(TypoRule(
                    rule_type="de_pattern",
                    pattern=pattern,
                    replacement=replacement,
                    description=desc,
                    severity="warning",
                    confidence=0.7,
                ))
        
        for char in "哈嘻呵嘿啊吧嗯哦唔呜嘎咯":
            if char not in existing_patterns:
                typo_rules.append(TypoRule(
                    rule_type="repeat_whitelist",
                    pattern=char,
                    description="合法重复字符",
                ))
        
        for rule in typo_rules:
            session.add(rule)
        
        if typo_rules:
            session.commit()
            logger.info(f"typo_rules: 已导入 {len(typo_rules)} 条")

        # political_rules
        existing = session.execute(select(PoliticalRule.pattern)).fetchall()
        existing_patterns = {r[0] for r in existing}
        
        political_rules = []
        for rule in DEFAULT_POLITICAL_RULES:
            if rule["pattern"] not in existing_patterns:
                political_rules.append(PoliticalRule(
                    rule_type="political_rule",
                    pattern=rule["pattern"],
                    replacement=rule.get("replacement"),
                    description=rule["description"],
                    severity=rule["severity"],
                    confidence=rule["confidence"],
                ))
        
        for wrong, correct in DEFAULT_INSTITUTION_NAMES.items():
            if wrong not in existing_patterns:
                political_rules.append(PoliticalRule(
                    rule_type="institution_name",
                    pattern=wrong,
                    replacement=correct,
                    description=f"机构名称不完整，应为'{correct}'",
                    severity="error",
                    confidence=0.95,
                ))
        
        for rule in political_rules:
            session.add(rule)
        
        if political_rules:
            session.commit()
            logger.info(f"political_rules: 已导入 {len(political_rules)} 条")

        # political_prompts
        if not session.execute(select(PoliticalPrompt)).fetchone():
            session.add(PoliticalPrompt(
                system_prompt=DEFAULT_POLITICAL_PROMPT,
                description="政治差错检测提示词",
                version="1.0.0",
            ))
            session.commit()
            logger.info("political_prompts: 已导入")

        # grammar_rules
        existing = session.execute(select(GrammarRule.pattern)).fetchall()
        existing_patterns = {r[0] for r in existing}
        
        grammar_rules = []
        for pattern, replacement, desc, confidence in DEFAULT_GRAMMAR_WORD_ORDER:
            if pattern not in existing_patterns:
                grammar_rules.append(GrammarRule(
                    rule_type="word_order",
                    pattern=pattern,
                    replacement=replacement,
                    description=desc,
                    confidence=confidence,
                ))
        
        for pattern, replacement, desc, confidence in DEFAULT_GRAMMAR_INCOMPLETE:
            if pattern not in existing_patterns:
                grammar_rules.append(GrammarRule(
                    rule_type="incomplete",
                    pattern=pattern,
                    replacement=replacement,
                    description=desc,
                    confidence=confidence,
                ))
        
        for rule in grammar_rules:
            session.add(rule)
        
        if grammar_rules:
            session.commit()
            logger.info(f"grammar_rules: 已导入 {len(grammar_rules)} 条")

        # punctuation_rules
        existing = session.execute(select(PunctuationRule.pattern)).fetchall()
        existing_patterns = {r[0] for r in existing}
        
        punctuation_rules = []
        for en, cn in DEFAULT_PUNCTUATION_MAPPING.items():
            if en not in existing_patterns:
                punctuation_rules.append(PunctuationRule(
                    rule_type="en_cn_mapping",
                    pattern=en,
                    replacement=cn,
                    description=f"英文标点'{en}'对应中文标点'{cn}'",
                ))
        
        for rule in punctuation_rules:
            session.add(rule)
        
        if punctuation_rules:
            session.commit()
            logger.info(f"punctuation_rules: 已导入 {len(punctuation_rules)} 条")

        # collocation_rules
        existing = session.execute(select(CollocationRule.pattern)).fetchall()
        existing_patterns = {r[0] for r in existing}
        
        collocation_rules = []
        for wrong, (correct, desc) in DEFAULT_COLLOCATION_ERRORS.items():
            if wrong not in existing_patterns:
                collocation_rules.append(CollocationRule(
                    rule_type="collocation_error",
                    pattern=wrong,
                    replacement=correct,
                    description=desc,
                    confidence=0.9,
                ))
        
        for rule in collocation_rules:
            session.add(rule)
        
        if collocation_rules:
            session.commit()
            logger.info(f"collocation_rules: 已导入 {len(collocation_rules)} 条")

        # collocation_prompts
        if not session.execute(select(CollocationPrompt)).fetchone():
            session.add(CollocationPrompt(
                system_prompt=DEFAULT_COLLOCATION_PROMPT,
                description="固定搭配检测提示词",
                version="1.0.0",
            ))
            session.commit()
            logger.info("collocation_prompts: 已导入")

        # ideology_prompts
        if not session.execute(select(IdeologyPrompt)).fetchone():
            session.add(IdeologyPrompt(
                system_prompt=DEFAULT_IDEOLOGY_PROMPT,
                description="意识形态风险检测提示词",
                version="1.0.0",
            ))
            session.commit()
            logger.info("ideology_prompts: 已导入")

        # knowledge_prompts
        if not session.execute(select(KnowledgePrompt)).fetchone():
            session.add(KnowledgePrompt(
                system_prompt=DEFAULT_KNOWLEDGE_PROMPT,
                description="知识错误检测提示词",
                version="1.0.0",
            ))
            session.commit()
            logger.info("knowledge_prompts: 已导入")

        # sensitive_words
        existing = session.execute(select(SensitiveWord.word)).fetchall()
        existing_words = {r[0] for r in existing}
        
        sensitive_words = []
        for category, words in DEFAULT_SENSITIVE_WORDS.items():
            for word in words:
                if word not in existing_words:
                    sensitive_words.append(SensitiveWord(
                        word=word,
                        category=category,
                        severity="error" if category != "advertising" else "warning",
                        source="default",
                    ))
        
        for word in sensitive_words:
            session.add(word)
        
        if sensitive_words:
            session.commit()
            logger.info(f"sensitive_words: 已导入 {len(sensitive_words)} 条")

        logger.info("规则初始化完成")


if __name__ == "__main__":
    asyncio.run(init_rules())
