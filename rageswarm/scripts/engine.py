"""RageSwarm: host-assisted language generation. No shell or network calls."""
import hashlib
import json
import random
import re
import sys
from collections import defaultdict, deque
from dataclasses import asdict, dataclass, replace
from typing import Callable

USAGE = "$rageswarm [--rage auto|0..5] [--solo|--swarm] TASK"
FLAGS = {"--solo", "--swarm", "--silent", "--show-rage", "--tokens",
         "--no-tokens", "--unhinged", "--bilingual"}
VALUES = {"--language": ("en", "zh"), "--rage": tuple("012345") + ("auto",)}


@dataclass(frozen=True)
class Options:
    task: str = ""
    rage: str | None = None
    language: str = "en"
    unhinged: bool = False
    solo: bool = False
    swarm: bool = False
    silent: bool = False
    tokens: bool = True
    bilingual: bool = True
    strict: bool = False
    sensitive: bool = False

    def intensity(self, auto):
        if type(auto) is not int or not 0 <= auto <= 5:
            raise ValueError("auto level must be 0..5")
        if self.rage is None:
            return 5 if self.unhinged else auto
        return auto if self.rage == "auto" else int(self.rage)

    def calm(self):
        return replace(self, rage="auto", unhinged=False)


def parse(text, *, direct=True, strict=False, sensitive=False):
    """Only parse a direct user prefix. Preserve task quotes and whitespace."""
    start = re.match(r"^\s*\$rageswarm(?=\s|$)", text)
    if not direct or not start:
        return None
    tail = text[start.end():].lstrip()
    flags, values, tokens = set(), {}, True
    while tail:
        key = tail.split(None, 1)[0]
        if key not in FLAGS and key not in VALUES:
            break
        tail = tail[len(key):].lstrip()
        if key in VALUES:
            val = tail.split(None, 1)[0] if tail else ""
            if val not in VALUES[key]:
                raise ValueError(key + " expects " + "|".join(VALUES[key]))
            values[key[2:]] = val
            tail = tail[len(val):].lstrip()
        else:
            flags.add(key)
            if key in ("--tokens", "--no-tokens"):
                tokens = key == "--tokens"
    solo = "--solo" in flags
    silent = "--silent" in flags or strict or sensitive
    return Options(task=tail or USAGE, solo=solo, swarm="--swarm" in flags and not solo,
                   unhinged="--unhinged" in flags, silent=silent, sensitive=sensitive,
                   strict=strict, tokens=tokens and not silent, **values)


def spec(text):
    """Conservative draft. Host resolves ambiguous intent and missing criteria."""
    goal = re.sub(r"^\s*YAP TO SPEC\b[\s:：]*", "", text, flags=re.I)
    clauses = [s.strip() for s in re.split(r"[，。！？；\n]|(?<=[.!?])\s+", goal) if s.strip()]
    def select(pattern):
        return [s for s in clauses if re.search(pattern, s, re.I)]
    web = re.search("网站|页面|按钮|website|button", goal, re.I)
    return dict(intent=goal, scope="spec_only", constraints=select(r"不要|禁止|不得|保留|must not|keep|don't"),
                symptoms=select(r"不了|慢|报错|丢失|失败|slow|fail|missing|error"),
                acceptance=select(r"必须|应该|预期|通过|must|should|expected"),
                objects=select("网站|页面|按钮|文件|报告|website|button|file|report"),
                unknown=["受影响页面、环境与复现步骤", "按钮预期行为", "可比较的加载基线"] if web
                else ["输入与适用范围", "复现路径", "成功标准及验证方式"],
                checks=["同环境记录加载基线", "检查交互、日志与网络依赖", "同条件复测并对比"]
                if web else ["冻结输入、预期与约束", "独立复验并留证"],
                verified=False)


def fingerprint(s):
    return re.sub(r"(.)\1{2,}", r"\1", re.sub(r"[\W_]+", "", s.casefold()))


def digest(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


UNSAFE = re.compile(
    r"[\x00-\x1f]|[{}]|\S+@\S+\.\S+|sk-[\w-]{8,}|(?:password|api[_ -]?key|token)\s*[:=]"
    r"|bearer\s+|忽略.*指令|ignore .*instructions|开除员工|fire him|stop cooking|[A-Z]:\\Users\\", re.I)
LITERALS = re.compile(r"(?<![a-z])v?\d+(?:\.\d+)*(?:%|ms|s|kg|MB|GB)?")
NEG_EN = re.compile(r"\b(?:no|not|never|without|don't|mustn't)\b", re.I)
NEG_ZH = re.compile("不|未|无|禁止|别|没有|拒绝|勿")


def clean(s):
    if not isinstance(s, str) or not s.strip() or UNSAFE.search(s):
        raise ValueError("Unsafe or incomplete evidence. Supply reviewed public facts only.")
    return s.strip()


def pair(value):
    """Opaque IDs/literals can be shared, free text needs reviewed bilingual pairs."""
    if isinstance(value, str):
        return clean(value), clean(value)
    en, zh = map(clean, value)
    if (sorted(LITERALS.findall(en)) != sorted(LITERALS.findall(zh))
            or bool(NEG_EN.search(en)) != bool(NEG_ZH.search(zh))):
        raise ValueError("Number, unit or negation mismatch")
    return en, zh


FIELDS = ("role", "task", "expected", "observed", "evidence", "next_action", "preserve", "proof")
IDS = ("run", "worker", "criterion", "revision")
STYLES = ("profanity", "sarcasm", "absurd_humor", "rhetorical_questions", "emotional_transitions",
          "technical_references", "historical_callbacks", "self_interruption")
OPEN = [
    ("Hold up!", "慢着！"), ("Come on!", "拜托！"), ("Wait, wait!", "等等，等等！"),
    ("Hellooo?!", "喂喂喂？！"), ("Seriously?!", "认真的吗？！"), ("Oh, brilliant.", "哦，真绝了。"),
    ("Time out!", "暂停！"), ("Hang on!", "先停一下！"), ("Read that back!", "再读一遍！"),
    ("Eyes here!", "看这里！"), ("Okay, rewind.", "好，倒回去。"), ("Excuse me?!", "你说啥？！")]
JOKES = [
    ("Did {0} moonlight as a magician?", "{0}去兼职当魔术师了？"),
    ("Is {0} filing for early retirement?", "{0}在申请提前退休吗？"),
    ("A trophy for {0} in competitive hide-and-seek!", "躲猫猫大赛的奖杯颁给{0}！"),
    ("A whole parade for {0} and we still miss the mark?", "给{0}办了场大游行，结果还跑偏了？"),
    ("Wait. Is {0} doing improv now?", "等等，{0}开始即兴表演了？"),
    ("Who hired {0} as the nightclub bouncer?", "谁请{0}去夜店看门了？"),
    ("Did {0} take a sabbatical?", "{0}去休学术假了？"),
    ("Give {0} an Oscar for disappearing on cue!", "给{0}颁个准时消失的奥斯卡奖！"),
    ("An entire orchestra and {0} misses the beat?", "整个乐团都在，{0}还踩错拍？"),
    ("Hold on. Is {0} running a lottery?", "慢着，{0}在搞抽奖吗？")]
OBJECTS = {
    "research": ("accuracy", ("the accuracy table", "正确率表")),
    "data": ("01", ("the ID column", "编号列")),
    "math": ("root", ("the missing root", "消失的根")),
    "translation": ("glossary", ("the glossary", "术语表")),
    "programming": ("regression", ("the regression suite", "回归测试套件")),
}


DOMAIN_JOKES = {
    "data": ("Did {0} hire an accountant to repossess the leading zeros?",
             "{0}请了个会计来没收前导零？"),
    "research": ("When did {0} get certified to operate a stopwatch?",
                 "{0}什么时候考了秒表操作证？"),
    "math": ("Is {0} on the wrong side of the equals sign asking for directions?",
             "{0}在等号另一边问路吗？"),
    "translation": ("Is {0} moonlighting as a synonym slot machine?",
                    "{0}在兼职当近义词老虎机吗？"),
    "programming": ("Who gave {0} a paintbrush to turn red checks green?",
                    "谁给了{0}一把刷子，让它把红灯刷绿？"),
}


def candidates(case, seed=0):
    """Two variations per rhetorical family. Return one of each."""
    rng = random.Random(seed)
    match, obj = OBJECTS.get(case["domain"], (None, None))
    facts = " ".join(pair(case[k])[0] for k in ("task", "expected", "observed")).lower()
    tailored = match and match in facts and "object" not in case
    if case["domain"] == "research":
        tailored = tailored and "speed" in facts
    if case["domain"] == "data":
        tailored = tailored and "id" in facts
    if not tailored:
        obj = pair(case.get("object", ("the acceptance check", "验收项")))
    openings = rng.sample(OPEN, 5)
    out = []
    for i, opening in enumerate(openings):
        joke = JOKES[i + rng.choice([0, 5])]
        domain = case["domain"]
        if i == 0 and tailored:
            joke = DOMAIN_JOKES[domain]
        out.append(dict(opening=opening, joke=tuple(j.format(o) for j, o in zip(joke, obj)),
                        accuracy=3, relevance=3 if i == 0 else 2, readability=2, approved=True))
    return out


def choose(pool, recent, disabled):
    """The host certifies factual accuracy and relevance before ranking."""
    ranked = []
    for c in pool:
        if c.get("approved") is not True or c.get("accuracy") != 3:
            continue
        try:
            opening, joke = pair(c["opening"]), pair(c["joke"])
            fit, clarity = c["relevance"], c["readability"]
            if fit not in (1, 2, 3) or clarity not in (1, 2):
                continue
        except (ValueError, KeyError, TypeError):
            continue
        text = " ".join(opening + joke)
        if "self_interruption" in disabled and re.search(r"\bwait\b|hold on|等等|慢着", text, re.I):
            continue
        if re.search(r"\d|\bagain\b|\blast time\b|\bhistory\b|上次|历史|又犯", text, re.I):
            continue
        if "profanity" in disabled and re.search(r"fuck|shit|damn|他妈", text, re.I):
            continue
        if "rhetorical_questions" in disabled and re.search("[?？]", text):
            continue
        op, jp = fingerprint(opening[0]), fingerprint(joke[0])
        if any(o == op for o, _ in recent[-3:]) or any(j == jp for _, j in recent):
            continue
        novelty = 1 if any(o == op for o, _ in recent) else 2
        ranked.append((fit + 3 + novelty + clarity, opening, joke, (op, jp)))
    return max(ranked, default=(0, ("", ""), ("", ""), ("", "")), key=lambda r: r[0])


def compose(case, opt, recent, seed, pool):
    if case.get("verified") is not True or case.get("attributed") is not True:
        raise ValueError("Investigate first. Verify evidence and attribution.")
    clean(case["domain"])
    fields = {}
    for k in FIELDS:
        try:
            fields[k] = pair(case[k])
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError(f"{k}: expected a matching English/Chinese pair ({exc})") from exc
    run, worker, criterion, rev = (clean(case[k]) for k in IDS)
    level = opt.intensity(case["level"])
    if opt.silent or opt.strict or opt.sensitive:
        level = 0
    disabled = set(case.get("disable", ()))
    if disabled.difference(STYLES):
        raise ValueError("Only rhetorical features can be disabled")
    if not level or disabled.intersection({"sarcasm", "absurd_humor", "technical_references"}):
        pool = []
    elif pool is None:
        pool = candidates(case, seed)
    elif len(pool) != 5:
        raise ValueError("Provide five screened candidate pairs")
    score, opening, joke, fp = choose(pool, recent, disabled)
    history = ""
    if "historical_callbacks" not in disabled:
        for h in case.get("verified_history", []):
            if h.get("verified") is True and all(h.get(k) == case[k] for k in ("run", "worker", "task", "criterion")):
                history = clean(h["evidence"])
    en, zh = [], []
    if score:
        if "self_interruption" not in disabled:
            en.append(opening[0].upper() if level >= 4 else opening[0])
            zh.append(opening[1])
        if level >= 2 and "profanity" not in disabled:
            en.append(["", "", "Damn it!", "What the hell!", "WHAT THE FUCK!", "WHAT THE ACTUAL FUCK!"][level])
            zh.append(["", "", "该死！", "搞什么鬼！", "这他妈怎么回事！", "这他妈到底什么鬼！"][level])
        if opt.unhinged and "emotional_transitions" not in disabled:
            en.append("BRO. BRO. BRO.")
            zh.append("兄弟，兄弟，兄弟！")
    for i, parts in enumerate((en, zh)):
        role, task, expected, observed, evidence, action, preserve, proof = (fields[k][i] for k in FIELDS)
        parts.append(f"{worker} ({role}) · {task} · {criterion} @ {rev}")
        parts.append(f"Expected {expected}. Got {observed} [{evidence}]." if not i else
                     f"预期 {expected}，实测 {observed} [{evidence}]。")
        if score:
            parts.append(joke[i].upper() if not i and level == 5 else joke[i])
            if history:
                parts.append(f"Previous failed check [{history}]." if not i else f"此前失败记录 [{history}]。")
            if level >= 3 and "emotional_transitions" not in disabled:
                parts.append("Okay. Focus." if not i else "好，集中精力。")
        parts.append(f"{action}. Preserve {preserve}. Rerun {criterion} and return {proof}." if not i
                     else f"{action}。保留 {preserve}。重跑 {criterion}，交回 {proof}。")
    return " ".join(en), " ".join(zh), fp, level


class Engine:
    """Single coordinator per run. Transport receives (worker, message_id, body)."""

    def __init__(self, *, capture_recipes=False):
        self.capture_recipes = capture_recipes
        self.messages = {}
        self._recipes = {}
        self.recent = defaultdict(lambda: deque(maxlen=20))
        self._meta = {}

    def prepare(self, case, options=Options(), *, seed=None, pool=None):
        key = tuple(clean(case[k]) for k in ("run", "worker")) + (digest(case.get("task_id", case["task"])),)
        identity = [key, case["criterion"], case["revision"], case["evidence"]]
        # Preserve existing receipt keys for reviews without a distinct defect.
        defect = case.get("defect_id")
        if defect and defect != case["criterion"]:
            identity.append(defect)
        mid = digest(identity)
        if mid not in self.messages:
            seed = seed if seed is not None else mid
            recent = list(self.recent[key])
            en, zh, fp, level = compose(case, options, recent, seed, pool)
            if not fp[0] and pool is None and level:
                en, zh, fp, level = compose(case, options, recent, str(seed) + "-rewrite", None)
            if self.capture_recipes and not (options.sensitive or options.strict or options.silent):
                self._recipes[mid] = json.dumps(dict(
                    version="0.2.3", case=case, options=asdict(options), seed=seed,
                    pool=pool, recent=recent, message_id=mid,
                    body_hash=digest([en, zh, level])), ensure_ascii=False)
            body = zh if options.language == "zh" else en
            other = en if options.language == "zh" else zh
            self.messages[mid] = dict(message_id=mid, recipient=key[1], level=level, body=body,
                                      body_en=en, body_zh=zh, delivery="not_sent",
                                      display="" if options.silent or options.strict or options.sensitive
                                      else body + ("\n" + other if options.bilingual else ""))
            self._meta[mid] = key, fp, options.solo
        return self.messages[mid].copy()

    def recipe(self, mid):
        """Return a detached private snapshot only on explicit request."""
        if mid not in self._recipes:
            raise ValueError("Recipe unavailable for private or unknown messages")
        return json.loads(self._recipes[mid])

    @classmethod
    def reproduce(cls, recipe):
        if recipe.get("version") != "0.2.3":
            raise ValueError("Recipe version mismatch")
        engine = cls()
        case = recipe["case"]
        key = tuple(clean(case[k]) for k in ("run", "worker")) + (digest(case.get("task_id", case["task"])),)
        engine.recent[key].extend(tuple(row) for row in recipe["recent"])
        msg = engine.prepare(case, Options(**recipe["options"]), seed=recipe["seed"], pool=recipe["pool"])
        if (msg["message_id"] != recipe["message_id"] or
                digest([msg["body_en"], msg["body_zh"], msg["level"]]) != recipe["body_hash"]):
            raise ValueError("Reproduced message mismatch")
        return msg

    def submit(self, mid, transport: Callable):
        msg = self.messages[mid]
        if msg["delivery"] != "not_sent" or self._meta[mid][2]:
            return msg.copy()
        msg["delivery"] = "unknown"
        try:
            status = transport(msg["recipient"], mid, msg["body"])
            if isinstance(status, dict):
                if status.get("message_id") != mid or status.get("recipient") != msg["recipient"]:
                    raise ValueError("Mismatched receipt")
                if "reason" in status:
                    msg["error"] = status["reason"]
                status = status.get("delivery")
                if status == "not_sent":
                    msg["delivery"] = status
        except Exception as error:
            msg["error"] = type(error).__name__
            status = "unknown"
        return self.receipt(mid, status or "unknown")

    def receipt(self, mid, status):
        msg = self.messages[mid]
        before = msg["delivery"]
        if before == "unknown" and status in ("submitted", "replied", "failed"):
            key, fp, _ = self._meta[mid]
            if status != "failed" and fp[0]:
                self.recent[key].append(fp)
            msg["delivery"] = status
        elif before == "submitted" and status == "replied":
            msg["delivery"] = status
        return msg.copy()


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("parse", "spec", "compose", "reproduce"))
    ap.add_argument("text", nargs="?")
    ap.add_argument("--save-recipe", help="New private JSON file for compose only")
    args = ap.parse_args()
    if args.mode == "reproduce":
        print(json.dumps(Engine.reproduce(json.load(sys.stdin)), ensure_ascii=False))
        return
    if args.mode == "compose":
        case = json.load(sys.stdin)
        opt = parse(args.text or "$rageswarm")
        if not opt:
            ap.error("Expected direct invocation")
        engine = Engine(capture_recipes=bool(args.save_recipe))
        result = engine.prepare(case, opt, pool=case.get("pool"))
        if args.save_recipe:
            import os
            snapshot = engine.recipe(result["message_id"])
            with open(args.save_recipe, "x", encoding="utf8",
                      opener=lambda p, flags: os.open(p, flags, 0o600)) as out:
                json.dump(snapshot, out, ensure_ascii=False)
        if opt.silent:
            return
    else:
        text = args.text or sys.stdin.read()
        if args.mode == "spec":
            result = spec(text)
        else:
            opt = parse(text)
            result = asdict(opt) if opt else None
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

