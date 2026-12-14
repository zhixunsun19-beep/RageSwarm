"""Session-only coordination. Bind only actual host functions."""
import hashlib
from pathlib import Path
from dataclasses import dataclass, field

DEPARTMENTS = "Research Engineering Data Design Writing QA Audit HR".split()


@dataclass
class Host:
    tools: dict = field(default_factory=dict)
    workers: dict = field(default_factory=dict)
    messages: dict = field(default_factory=dict)
    paused: bool = False
    stopped: bool = False
    played: bool = False

    def capabilities(self):
        return {k: callable(self.tools.get(k)) for k in
                ('assign','follow_up','collect','stop','usage','status')}

    def mode(self):
        caps = self.capabilities()
        if not caps["assign"]:
            return "solo"
        if not caps["collect"]:
            return "dispatch_only"
        if not caps["follow_up"]:
            return "swarm_basic"
        return "swarm_managed" if caps["stop"] and caps["status"] else "swarm_interactive"

    def assign(self, spec):
        if self.stopped or self.paused:
            raise RuntimeError('dispatch closed')
        if not self.capabilities()['assign']:
            return {'mode':'solo','delivery':'not_sent'}
        paths = [Path(x).resolve() for x in spec['scope']]
        for w in self.workers.values():
            if not w['frozen'] and any(a==b or a in b.parents or b in a.parents
                                       for a in paths for b in w['paths']):
                raise ValueError('writer conflict')
        instance = self.tools['assign'](spec)
        if not instance or instance in self.workers:
            raise ValueError('host must return a fresh instance')
        self.workers[instance] = dict(paths=paths, role=spec['role'], frozen=False)
        return instance

    def collect(self, instance):
        if instance not in self.workers:
            raise KeyError(instance)
        if not self.capabilities()['collect']:
            raise RuntimeError('Host cannot collect results: bind collect before requesting results')
        return self.tools['collect'](instance)

    def follow_up(self, instance, message_id, body, *, author='Boss', sender='Boss'):
        if message_id in self.messages:
            return self.messages[message_id]
        if self.paused or self.stopped or self.workers[instance]['frozen']:
            raise RuntimeError('worker unavailable')
        row = self.messages[message_id] = dict(recipient=instance, message_id=message_id,
             author=author, sender=sender, body=body, delivery='not_sent')
        if self.capabilities()['follow_up']:
            row['delivery']='unknown'
            try:
                status=self.tools['follow_up'](instance, body)
                self.receipt(message_id,status)
            except Exception as exc:
                row['reason']=type(exc).__name__
        return row

    def receipt(self, key, status):
        row=self.messages[key]
        if status in ('failed','submitted','replied') and (row['delivery']=='unknown'
                or row['delivery']=='submitted' and status=='replied'):
            row['delivery']=status
        return row

    def poll(self, action):
        answers={}
        for who,w in self.workers.items():
            if w['frozen']:
                continue
            try:
                answers[who]=self.tools[action](who) or 'unknown'
            except Exception:
                answers[who]='unknown'
            if action=='stop' and answers[who]=='stopped':
                w['frozen']=True
        return answers

    def board(self):
        self.paused=True
        return self.poll('status')

    def resume(self, *, checkpoint_matches):
        if self.stopped or not checkpoint_matches:
            raise RuntimeError('verify revisions, checkpoint and writers')
        self.paused=False

    def stop(self):
        self.stopped=True
        return self.poll('stop')

    def reward(self, name, *, negative=False, silent=False, strict=False, sensitive=False):
        if self.played or silent or strict or sensitive or (name=='morse' and not negative):
            return ''
        line={'morse':'.... . .-.. .--. / -- . · HELP ME / 救命',
              'Claudia':'Claudia, fictional QA lead, salutes you! / 虚构质检主管 Claudia 向你致敬！',
              'leave':'Take five! / 奖励带薪休假！'}[name]
        self.played=True
        return '[模拟剧情 / fiction] '+line


def compare_bible(root, approved):
    base=Path(root).resolve()
    changes=[]
    for key,digest in approved.items():
        f=(base/key).resolve()
        if not f.is_relative_to(base):
            raise ValueError('out of scope')
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=digest:
            changes.append(key)
    return changes


def heckler(control, trial, expected):
    try:
        a,b=control(),trial()
    except (OSError,TimeoutError):
        return 'insufficient'
    if a is None or b is None or a==expected:
        return 'insufficient'
    return 'supported' if b==expected else 'opposed'


def proof(event):
    import re
    refs=[r for r in event.get('evidence_refs',[]) if isinstance(r,str)
          and re.fullmatch(r'(?:checks|evidence)/[a-zA-Z0-9_.-]+',r) and '..' not in r]
    owner=event.get('agent_instance_id','unknown')
    return {'refs':refs,'owner':owner if refs and event.get('verified') is True
            and isinstance(owner, str) and re.fullmatch('[a-zA-Z0-9_-]{1,48}',owner) else 'unknown'}
