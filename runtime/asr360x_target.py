#!/usr/bin/env python3
"""Local ASR target selection. No checkout, fetch, stash or automatic promotion."""
from __future__ import annotations
import argparse
import base64
import json
import os
from pathlib import Path
import re
import subprocess
from datetime import datetime, timezone

import asr360x_context as context
import asr360x_profile_store as store

YL = 'gui/lv_watch/lv_apps/yl/yl.h'
CONF = 'product/craneg_modem/config/'
STAMP = re.compile(r'(?<!\d)\d{8}_\d{4}(?!\d)')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unpack(text):
    return json.loads(base64.urlsafe_b64decode(text))


def pack(data):
    return base64.urlsafe_b64encode(store.encoded(data)).decode('ascii')


def normalized(text):
    return re.sub(r'[\s_-]', '', text.casefold()).replace('小程序协议', '小程序').replace('app协议', 'app')


def flash(profile):
    name = profile['artifacts']['zipName'].lower()
    if re.search(r'_(?:8|16)\+8mb[_.]', name):
        return 'dual'
    if re.search(r'_(?:0?8|16)mb[_.]', name):
        return 'single'
    raise ValueError('未识别 Flash 构建布局: ' + name)


def clean(text):
    return re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/',
                  lambda m: m[0] if m[0].startswith('"') else '\n' * m[0].count('\n'),
                  text.lstrip('\ufeff'), flags=re.S)


def definitions(text, expression, allowed):
    """Accept only the known header guards; an unknown conditional is not evidence."""
    stack = []
    for line in clean(text).splitlines():
        code = re.match(r'\s*#\s*(\w+)\s*(.*)', line)
        if not code:
            continue
        op, value = code[1], code[2].strip()
        if op in ('if', 'ifdef', 'ifndef'):
            stack.append((op, value))
        elif op in ('else', 'elif') and stack:
            stack[-1] = (op, value)
        elif op == 'endif' and stack:
            stack.pop()
        elif op in ('define', 'undef') and re.match(expression, value):
            require(op == 'define' and all(x in allowed for x in stack), f'无法证明宏生效: {line} {stack}')
            yield value, stack.copy()


def source(read, screen=''):
    text = read(YL)
    allowed = {('ifndef', '_YL_WORK_H_'), ('ifdef', 'IS_QT212_LCD')}
    macros = list(definitions(text, r'yl_(?:device_name|device_ver|hw_ver|soft_ver)\b', allowed))
    values = context.yl_defines(text)
    require(len(values) == len(macros) == 4, '缺少或重复的 yl.h 身份宏')
    if any(('ifdef', 'IS_QT212_LCD') in stack for _, stack in macros):
        cfg = read(CONF + 'watch_lite/lv_watch_conf.h')
        qt = list(definitions(cfg, r'IS_QT212_LCD\b', {('ifndef','LV_WATCH_CONF_H')}))
        require(len(qt) == 1, 'IS_QT212_LCD 未确认生效')
    if screen:
        cfg = clean(read(CONF + 'watch/lv_conf.h'))
        dims = []
        for axis in ('HOR', 'VER'):
            hits = re.findall(r'^\s*#define\s+LV_' + axis + r'_RES_MAX\s+\(?(\d+)\)?\s*$', cfg, re.M)
            require(len(hits) == 1, '屏幕尺寸缺失或冲突')
            dims.append(hits[0])
        require('x'.join(dims) == screen, f'屏幕不符: {dims} / {screen}')
    ver = values['yl_device_ver']
    return dict(device=values['yl_device_name'], hardware=values['yl_hw_ver'], soft=values['yl_soft_ver'],
                version=ver, family=store.version_family(ver), screen=screen)


def check_identity(row, identity, record):
    binding = record['binding']
    require(record['profileSha256'] == store.digest(store.encoded(record['profile'])), '构建记录校验失败')
    expected = dict(device=binding['ylDeviceName'], hardware=binding['ylHwVer'],
                    family=store.version_family(binding['versionFamily']), soft=row['soft'], screen=row.get('screen',''))
    for key, value in expected.items():
        require(value == identity[key], f"{row['branch']} {key} 不符: 登记 {value} / 实际 {identity[key]}")
    require(binding['branch'] == row['branch'] and flash(record['profile']) == row['flash'], '分支或 Flash 与构建记录冲突')


def pick(rows, target, branch='', layout='', protocol='', screen='', confirmed=''):
    variants = {r['variant'] for r in rows if not target or normalized(target) in
                {normalized(a) for a in [r['name'], *r.get('aliases', [])]}}
    options = [r for r in rows if (not branch or r['branch'] == branch) and r['variant'] in variants]
    scope = [row for row in options if (not layout or row['flash'] == layout) and
             (not protocol or row['protocol'] == protocol) and (not screen or row.get('screen') == screen)]
    candidates = [row for row in scope if branch or row['role'] in ('primary', 'unique')]
    # An approved default only breaks a tie between the same product's two Flash layouts.
    if target and not branch and not layout and len(candidates) == 2:
        products = {(r['name'], r['protocol'], r.get('screen', '')) for r in candidates}
        defaults = [r for r in candidates if r['role'] == 'primary' and r.get('defaultWhenFlashOmitted') is True]
        if len(products) == 1 and {r['flash'] for r in candidates} == {'single', 'dual'} and len(defaults) == 1:
            candidates = defaults
    detail = '；'.join(f"{r['branch']} {r.get('hardware','?')} {r.get('soft','?')} {r.get('series','?')} {r['flash']} {r['role']}" for r in scope or options)
    if scope and all(r['role'] == 'ask' for r in scope) and not branch:
        raise ValueError('非本人负责，每次切换前须单独提问并确认完整分支: ' + detail)
    require(len(candidates) == 1, '无唯一已确认目标，不回退、不切换。候选: ' + (detail or '无'))
    row = candidates[0]
    require(row['role'] != 'ask' or confirmed == row['branch'], '非本人负责，每次切换前须单独提问: ' + detail)
    require(row['role'] != 'unverified', '仅审计候选，归属/配置未核实: ' + detail)
    return row


class Catalog:
    def __init__(self, repo):
        self.repo = repo.resolve()
        self.root = store.store_root(self.repo)
        self.path = self.root / 'maintenance.json'
        data = store.read_object(self.path) if self.path.exists() else {'schemaVersion':1, 'lines':[]}
        # Opt in per shared repository. Other catalogs retain their existing policy.
        self.light = data.get('dailyMode') == 'light'
        self.rows = data['lines']
        self.lines = {r['branch']:r for r in self.rows}
        require(data['schemaVersion'] == 1 and len(self.rows) == len(self.lines), '维护登记格式错误或分支重复')
        self.refs = {}

    def git(self, *args):
        return store.git(self.repo, *args)

    def collect(self):
        if not self.refs:
            text = self.git('for-each-ref', '--format=%(refname)%09%(objectname)', 'refs/heads', 'refs/remotes/origin')
            self.refs = dict(line.split('\t') for line in text.splitlines())
        return self.refs

    def record(self, row):
        path = self.root / 'records' / (store.digest(row['branch'].encode())[:24]+'.json')
        require(path.exists(), '未登记构建参数: '+row['branch'])
        return store.read_object(path)

    def rivals(self, row):
        # Only alert on potential replacements. Never select by date, naming pattern or upstream.
        stems = {re.sub(r'20\d{6}$','', r['branch']) for r in self.rows if r['variant'] == row['variant']}
        names = {re.sub('^refs/(?:heads|remotes/origin)/','', ref) for ref in self.collect()}
        separate = set(row.get('separateRefs', []))
        return sorted(b for b in names - self.lines.keys() - separate if any(b.startswith(stem) for stem in stems))

    def inspect(self, row, *, live=False, strict=True, implicit=False, release=False):
        b = row['branch']
        daily = self.light and not release
        notices = []
        refs = self.collect()
        head = refs.get('refs/heads/'+b)
        remote = refs.get('refs/remotes/origin/'+b)
        require(head, f'缺本地完整引用 refs/heads/{b}；跟踪引用={remote}，不自动创建')
        if implicit or (self.light and release and row['role'] in ('primary','unique')):
            peers = [r for r in self.rows if r['variant'] == row['variant']]
            require(pick(peers,'') == row, '维护线用途不一致: '+b)
            if self.light and len(peers) > 1 and row['role'] != 'primary':
                detail = '；'.join(f"{r['branch']} {r.get('hardware','?')} {r.get('soft','?')} {r.get('series','?')}" for r in peers)
                raise ValueError('同变体有多条已登记分支，缺明确主线: '+detail)
            rivals = self.rivals(row)
            if rivals:
                require(daily, f'发现未登记同系列候选，先确认: {b} / {rivals}')
                notices.append(f'另有未登记同系列候选 {rivals}，仍用 {b}，不自动换线')
        ahead, behind = (0,0)
        if remote and head != remote:
            ahead, behind = map(int, self.git('rev-list','--left-right','--count',head+'...'+remote).split())
            if behind:
                delta = f'{b} 本地/跟踪引用 +{ahead}/-{behind}'
                require(daily or not strict, delta+'，请确认来源，不自动同步')
                if daily:
                    notices.append(delta+'，使用本地分支，不自动同步')
        record = self.record(row)
        def read(path):
            return (self.repo / path).read_text(encoding='utf-8-sig',errors='replace') if live else self.git('show',head+':'+path)
        ident = source(read,row.get('screen',''))
        links = re.findall(r'^\s*lv_apps/(yl/akq_tls_link|akq_xcx_protocal/xcx_link)\.c\s*$', read('gui/lv_watch/CMakeLists.txt'), re.M)
        expected = 'yl/akq_tls_link' if row['protocol']=='app' else 'akq_xcx_protocal/xcx_link'
        require(links == [expected], f'协议链接源不符: {expected} / {links}')
        check_identity(row,ident,record)
        require(ident['hardware'] == row['hardware'] and ident['family'] == row['family'], '维护登记与构建绑定不一致')
        if strict and not daily and row.get('series'):
            require(series(ident['version']) >= series(row['series']), '低于已核实版本基线: '+row['series'])
        if implicit and not release and not daily:
            last = last_receipt(self, row['variant'])
            if last and last['branch'] != b and not reviewed_transition(row,last):
                raise ValueError(f"上次交付 {last['branch']} {last['hardware']} {last['soft']} {last['version']}；"
                                 f"拟选 {b} {ident['hardware']} {ident['soft']} {ident['version']}，需确认维护线")
        if live:
            require(self.git('branch','--show-current') == b and self.git('rev-parse','HEAD') == head, '工作树分支或 HEAD 已变化')
        return dict(branch=b,head=head,variant=row['variant'],role=row['role'],protocol=row['protocol'],flash=row['flash'],
                    tracking={'head':remote,'ahead':ahead,'behind':behind},**ident,
                    **({'warnings': notices} if notices else {}))

    def current(self, *, ticket='', once='', own=(), readonly=False, release=False, baseline=False):
        require(Path(self.git('rev-parse','--show-toplevel')).resolve() == self.repo,'必须使用工作树根目录')
        b = self.git('branch','--show-current')
        if self.light and readonly and not release:
            # ZenTao needs an exact mapping, not permission to build or change branches.
            require(b, '当前不是完整分支；请明确禅道目标')
            try:
                identity = source(lambda path: (self.repo / path).read_text(encoding='utf-8-sig',errors='replace'))
            except (OSError, ValueError, KeyError):
                # Missing/ambiguous macros must never satisfy a version-qualified map.
                identity = dict(device='',version='',hardware='',soft='')
            return dict(branch=b, head=self.git('rev-parse','HEAD'), **identity)
        row = self.lines.get(b)
        require(row and row['role'] != 'unverified', f'未核实的维护目标: {b}；不从目录、日期或禅道推断')
        if self.light and baseline and not release:
            require(ticket, '缺少任务开始时的基线')
            data = dict(branch=b, head=self.git('rev-parse','HEAD'), variant=row['variant'])
            self.verify(ticket, data, own)
            return data
        if not readonly:
            require(not once or once == b, '单次授权与当前分支不符')
            require(row['role'] in ('primary','unique') or ticket or once == b, f'非默认线需本次明确指定: {b}')
        result = self.inspect(row,live=True,strict=not readonly,implicit=not (readonly or ticket or once), release=release)
        if ticket:
            self.verify(ticket,result,own)
        return result

    def paths(self, staged_scope=None):
        # Keep both XY columns, Unicode and whitespace in paths. A rename touches two paths.
        status = subprocess.run(['git','-C',str(self.repo),'--no-optional-locks','status',
                                 '--porcelain=v1','--untracked-files=all','--no-renames','-z'],
                                check=True, capture_output=True, timeout=30).stdout.decode('utf-8')
        paths = [p for p in status.split('\0') if p]
        result = {'statusPaths':paths}
        if staged_scope is not None:
            staged = [p[3:] for p in paths if p[0] not in ' ?!']
            result['stagedPaths'] = staged
            if staged_scope:
                extra = set(staged) - {p.replace('\\','/') for p in staged_scope}
                require(not extra, f'暂存区含任务以外的文件: {sorted(extra)}；保留现场')
        return result

    def ticket(self, data):
        return pack(dict(repo=str(self.repo),store=str(self.root),branch=data['branch'],head=data['head'],variant=data['variant']))

    def verify(self, token, data, own=()):
        start = unpack(token)
        expected = unpack(self.ticket(data))
        for key in ('repo','store','branch','variant'):
            require(start[key] == expected[key],f'任务 {key} 不符: {start[key]} / {expected[key]}')
        head = start['head']
        for sha in own:
            require(re.fullmatch('[0-9a-f]{40,64}',sha) and self.git('rev-list','--parents','-1',sha) == sha+' '+head,
                    '不是本任务已核实的单父连续提交: '+sha)
            head = sha
        require(head == data['head'],f"任务 HEAD 意外变化: {head} / {data['head']}")

    def zen(self, data):
        info = context.RepoInfo(self.repo, '', data['branch'], data['head'], '', data['device'],data['version'],data['hardware'])
        mapped = context.context_from_info(info)
        require(mapped['mapping_status']=='confirmed', '无精确已确认的禅道目标: '+data['branch'])
        return {**data, **{k:mapped[k] for k in ('project_name','product_name','project_id','product_id','mapping_status','mapping_source')}}

    def evidence(self, version):
        require(STAMP.fullmatch(version) or STAMP.search(version), '无明确测试版本: '+version)
        matches = {}
        for folder in ('deliveries','releases'):
            for path in (self.root / folder).glob('*.json'):
                doc = store.read_object(path)
                ver = doc.get('version','')
                if version != ver and version not in STAMP.findall(ver):
                    continue
                if folder == 'deliveries':
                    require(doc.get('verified') is True,'非成功交付: '+str(path))
                    branch, sha = doc['branch'], doc['head']
                else:
                    require(store.digest(store.encoded(doc['profile'])) == doc['profileSha256'],'发布配置校验失败: '+str(path))
                    branch, sha = doc['binding']['branch'],doc['commit']
                aliases = [r['branch'] for r in self.rows if branch in r.get('formerBranches',[])]
                require(len(aliases)<=1, '历史别名冲突')
                branch = aliases[0] if aliases else branch
                matches.setdefault((branch,sha,ver),dict(branch=branch,head=sha,version=ver,evidence=folder))
        return list(matches.values())

    def test_source(self, versions, target, port=''):
        if not versions:
            return {'status':'unknown','note':'未提供测试包，不能据禅道项目认定同源'}
        found, missing = [], []
        for version in versions:
            hits = self.evidence(version)
            if self.light and not hits and not port:
                missing.append(version)
                continue
            require(len(hits)==1,f'{version} 来源未核实或不唯一: {hits}；仅只读分析')
            found.extend(hits)
        others = {v['branch'] for v in found if v['branch'] != target}
        require(not others or others == {port},f'测试来源 {sorted(others)} 与目标 {target} 不符，需要明确跨线移植授权')
        if missing:
            return {'status':'unknown','sources':found,'unresolved':missing,
                    'note':'无对应本地回执，不认定同源；仅按已确认目标独立核查'}
        return {'status':'port' if others else 'same-line','sources':found}


def bug_versions(path, bug_id):
    rows = [r for r in store.read_object(path)['bugs'] if str(r['id']) == str(bug_id)]
    require(len(rows)==1,'指定 Bug 缺失或重复')
    row = rows[0]
    recent = STAMP.findall(json.dumps(row.get('lastActivation'), ensure_ascii=False))
    original = STAMP.findall(' '.join(str(row.get(k,'')) for k in ('title','steps','actual','openedBuild','version')))
    return sorted(set(recent or original or STAMP.findall(json.dumps(row.get('historyRecords'),ensure_ascii=False))))


def guard(repo):
    """Used by project preparation and build owners; repositories without this policy are unchanged."""
    catalog = Catalog(repo)
    if os.environ.get('ASR_TASK_TARGET'):
        return catalog.current(ticket=os.environ['ASR_TASK_TARGET'])
    if catalog.path.exists():
        branch = catalog.git('branch','--show-current')
        if branch not in catalog.lines and not any(branch in catalog.rivals(r) for r in catalog.rows):
            return None  # Unrelated products keep their existing owner.
        return catalog.current()


def series(version):
    found = re.findall(r'(?:^|_)V(\d+)\.(\d+)\.(\d+)(?:_|$)', version)
    require(len(found)==1, '缺少唯一的版本系列: '+version)
    return tuple(map(int,found[0]))


def delivery_path(catalog, data):
    return catalog.root / 'deliveries' / (store.digest(store.encoded([data['variant'],data['releaseTime']]))+'.json')


def last_receipt(catalog, variant):
    prior = []
    for path in (catalog.root/'deliveries').glob('*.json'):
        item = store.read_object(path)
        require(item.get('verified') is True and path == delivery_path(catalog,item),'无效交付回执: '+str(path))
        if item['variant'] == variant:
            require(STAMP.fullmatch(item['releaseTime']), '回执时间无效: '+str(path))
            prior.append(item)
    return max(prior, key=lambda item:item['releaseTime'],default=None)


def reviewed_transition(row, last):
    transition = row.get('transition', {})
    return bool(transition.get('evidence')) and all(transition.get(k) == last[k] for k in
               ('branch','head','family','hardware','soft','version','releaseTime'))


def continuity(catalog, data):
    row = catalog.lines[data['branch']]
    version = series(data['version'])
    if row.get('series'):
        require(version >= series(row['series']), '低于已核实版本基线: '+row['series'])
    last = last_receipt(catalog,data['variant'])
    if not last:
        return 'NO_VERIFIED_HISTORY'
    reviewed = reviewed_transition(row,last)
    keys = ['flash','screen','protocol']
    if data.get('folder') and last.get('folder'):
        # A verified folder move changes only the root for this exact prior receipt.
        move = row.get('rootMigration', {})
        moved = (move.get('evidence') and move.get('receiptSha256') == store.digest(store.encoded(last))
                 and last['branch'] == data['branch'] and move.get('folder') == last['folder']
                 and move.get('source') == last['root'] and move.get('destination') == data['root'])
        keys += ['folder'] if moved else ['root','folder']
    if not reviewed:
        keys += ['branch','hardware','family']
        require(version >= series(last['version']),f"疑似版本回退: {last['version']} -> {data['version']}")
        keys += ['soft','device']
        try:
            catalog.git('merge-base','--is-ancestor',last['head'],data['head'])
        except store.StoreError as exc:
            raise ValueError('无法确认上次发布提交为当前祖先: '+last['head']+' / '+data['head']) from exc
    for key in keys:
        require(last[key] == data[key],f'上次交付 {key} 冲突: {last[key]} -> {data[key]}')
    require(data['releaseTime'] >= last['releaseTime'], '发布目录时间早于已核实交付')
    if data['releaseTime'] == last['releaseTime']:
        require(all(data[k] == last[k] for k in ('head','branch','version','soft')), '同时间交付的来源已变化')
    return ('REVIEWED_TRANSITION:' if reviewed else 'MATCHED:') + last['releaseTime']


def release_plan(catalog, args):
    data = catalog.current(ticket=args.ticket, release=True)
    stamp = args.time
    require(re.fullmatch(r'\d{8}_\d{4}',stamp),'缺少发布时间')
    datetime.strptime(stamp,'%Y%m%d_%H%M')
    data.pop('tracking')
    data.update(releaseTime=stamp,repo=str(catalog.repo),root='',folder='')
    if not args.local:
        review = catalog.lines[data['branch']].get('releaseReview',{})
        require(data['role'] in ('primary','unique') or (review.get('head') == data['head'] and
                review.get('releaseTime') == stamp and review.get('evidence')),
                '非默认线需单独确认本次正式发布来源、提交和时间，单次切换授权不等于发布授权')
    if not args.keep:
        data['version'] = STAMP.sub(stamp,data['version'],count=1)
    require(len(STAMP.findall(data['version']))==1, '正式版本必须有唯一时间戳')
    if args.adapter:
        profile = store.validate_profile(store.read_object(args.adapter), catalog.repo)
        require(flash(profile)==data['flash'],'显式构建配置 Flash 不匹配')
        store.assert_binding(profile.get('contextBinding',{}),store.live_binding(catalog.repo,profile))
    if not args.local:
        uploader = Path.home()/'.codex/skills/akq-firmware-release/scripts/fnos_upload_release.js'
        cmd = [args.node,str(uploader),'--repo',str(catalog.repo),'--release-time',stamp,'--target-json','--require-mapped-product-folder']
        if args.keep:
            cmd += ['--keep-device-ver']
        if args.folder:
            cmd += ['--remote-product-folder',args.folder]
        run = subprocess.run(cmd,capture_output=True,encoding='utf-8',timeout=20)
        require(not run.returncode,run.stderr.strip() or '发布目录解析失败')
        mapped = json.loads(run.stdout)
        require(mapped['branch']==data['branch'] and data['head'].startswith(mapped['commit']) and
                mapped['deviceVer']==data['version'] and mapped['folder'], '目录解析与发布身份不符')
        data.update(root=mapped['root'],folder=mapped['folder'])
    history = continuity(catalog,data)
    return dict(branch=data['branch'],head=data['head'],version=data['version'],folder=data['folder'],root=data['root'],
                history=history,plan=pack(data))


def verify_plan(catalog, token, state=None):
    data = unpack(token)
    require(data['repo']==str(catalog.repo) and data['folder'], '没有对应工作树的上传计划')
    if state is None:
        live = catalog.current(ticket=catalog.ticket(data), release=True)
        for k in ('branch','head','variant','flash','soft','hardware','family','version','screen','protocol'):
            require(live[k]==data[k], '发布中目标已变化: '+k)
        continuity(catalog,data)
        return {'status':'UPLOAD_TARGET_MATCHED'}
    doc = store.read_object(state)
    require(all(doc.get(k) is True for k in ('build_succeeded','package_succeeded','upload_succeeded')) and
            Path(doc['repo']).resolve()==catalog.repo and doc['branch']==data['branch'] and doc['commit'] and
            data['head'].startswith(doc['commit']) and doc['release_time']==data['releaseTime'] and
            doc['device_ver']==data['version'] and doc.get('source_hash') and doc.get('files'), '上传状态不能证明本次成功交付')
    path = delivery_path(catalog,data)
    with store.record_lock(path.parent/'index.json'):
        if path.exists():
            old = store.read_object(path)
            require(all(old.get(k)==v for k,v in data.items()),'已有同时间不同来源交付，保留原回执')
        else:
            store.atomic_write(path,store.encoded(dict(data,verified=True,sourceHash=doc['source_hash'],
                recordedAt=datetime.now(timezone.utc).isoformat(),evidence='controller: verified remote names and sizes')))
    return {'status':'RECORDED','path':str(path)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['resolve','begin','commit','zen','origin','release','upload','record','check','guard'])
    p.add_argument('--repo',type=Path,default=Path.cwd())
    for key in ('branch','target','confirmed-switch','once','screen','port-from','bug-id','time','folder','plan'):
        p.add_argument('--'+key,default='')
    p.add_argument('--flash',choices=('single','dual'),default='')
    p.add_argument('--protocol',choices=('app','xcx','lz'),default='')
    p.add_argument('--ticket',default=os.environ.get('ASR_TASK_TARGET',''))
    p.add_argument('--own-commit',action='append',default=[])
    p.add_argument('--path',action='append',default=[],help='Expected staged file (repository-relative, repeatable)')
    p.add_argument('--tested-version',action='append',default=[])
    p.add_argument('--bug-json',type=Path)
    p.add_argument('--adapter',type=Path)
    p.add_argument('--state',type=Path)
    p.add_argument('--keep',action='store_true')
    p.add_argument('--local',action='store_true')
    p.add_argument('--node',default='node')
    a = p.parse_args()
    try:
        if a.action == 'guard':
            checked = guard(a.repo)
            for note in (checked or {}).get('warnings', []):
                print(json.dumps(note, ensure_ascii=True))
            return 0
        c = Catalog(a.repo)
        if a.action=='resolve':
            require(a.branch or a.target,'请明确目标或完整分支')
            row = pick(c.rows,a.target,a.branch,a.flash,a.protocol,a.screen,a.confirmed_switch)
            result = c.inspect(row,implicit=not a.branch)
        elif a.action in ('origin','begin','commit','check','zen'):
            if a.action=='commit':
                require(a.ticket,'提交前必须提供任务开始时的 ticket')
            if a.action=='begin':
                if c.light and (a.target or a.flash or a.protocol or a.screen):
                    # Already in the intended checkout: resolve and capture its baseline in one pass.
                    require(a.target or a.branch, '请明确目标或完整分支')
                    a.branch = pick(c.rows,a.target,a.branch,a.flash,a.protocol,a.screen,a.once)['branch']
                require(a.branch,'开始修改前必须指定已解析的完整分支')
            if a.action=='origin':
                require(a.branch in c.lines, '需明确目标完整分支')
                result = {'branch':a.branch}
            else:
                result = c.current(ticket=a.ticket,once=a.once,own=a.own_commit,
                                   readonly=a.action=='zen',baseline=a.action=='commit')
                require(not a.branch or a.branch == result['branch'], '目标与实际分支不符: '+result['branch'])
                if a.action=='zen':
                    result = c.zen(result)
                if a.action in ('begin','commit'):
                    result['ticket'] = c.ticket(result)
                    if c.light:
                        result.update(c.paths(a.path if a.action=='commit' else None))
                        require(c.git('branch','--show-current') == result['branch'] and c.git('rev-parse','HEAD') == result['head'],
                                '检查工作区期间分支或 HEAD 已变化')
                    else:
                        result['statusPaths'] = c.git('--no-optional-locks','status','--porcelain=v1','--untracked-files=all').splitlines()
            if a.action in ('origin','begin'):
                versions = a.tested_version.copy()
                if a.bug_json or a.bug_id:
                    require(a.bug_json and a.bug_id,'需要同时指定原始 bugs.json 和 Bug 编号')
                    versions += bug_versions(a.bug_json,a.bug_id)
                result['testSource'] = c.test_source(sorted(set(versions)),result['branch'],a.port_from)
        elif a.action=='release':
            result = release_plan(c,a)
        else:
            require(a.plan and (a.action!='record' or a.state),'缺少发布计划或上传回执')
            result = verify_plan(c,a.plan,a.state if a.action=='record' else None)
        print(json.dumps(result,ensure_ascii=a.action in ('release','record','upload')))
        return 0
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
        print(json.dumps({'status':'STOP','reason':str(exc)},ensure_ascii=False))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
