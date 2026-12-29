"""Read-only local checks against the teaching checkout. No network or state writes."""
import hashlib
import importlib.util
import io
import json
import os
import re
import zipfile
from pathlib import Path, PureWindowsPath

import core

TEACH = Path(os.getenv('VMAX_TEACHING_ROOT', Path(__file__).resolve().parent.parent/'lab27-skills')).resolve()
SCHEMAS = TEACH/'core/schemas/vmax'


class Invalid(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Invalid(reason)


def unique(pairs):
    d = dict(pairs)
    require(len(d) == len(pairs), 'DUPLICATE_KEY')
    return d


def parse(data):
    result = json.loads(data.decode('utf-8-sig'), object_pairs_hook=unique)
    require(isinstance(result, dict), 'NOT_OBJECT')
    return result


def schema(data, name):
    from jsonschema import Draft202012Validator
    path = TEACH/'schemas' if name == 'portable-checkpoint' else SCHEMAS
    validator = Draft202012Validator(parse((path/(name+'.schema.json')).read_bytes()))
    require(validator.is_valid(data), 'INVALID_'+name.upper())


def kind(ref):
    if not isinstance(ref, str) or not ref.strip():
        return 'unknown'
    if re.match(r'(?i)^(drive|gdrive|s3|gs|cloud|onedrive|google_drive):|^https?://(drive|docs)\.google\.com/',ref):
        return 'cloud'
    if re.match(r'(?i)^https?://',ref):
        return 'external'
    if re.match(r'^[A-Za-z]:',ref) or re.search(r'\.[a-zA-Z0-9]+:',ref):
        return 'local'  # local_path rejects drive letters and alternate streams
    if re.match(r'^[a-zA-Z][\w+.-]+:',ref):
        return 'unknown'
    return 'local'


def local_path(root, ref):
    require(kind(ref)=='local','UNVERIFIED_REFERENCE')
    win = PureWindowsPath(ref)
    require(not win.drive and not win.root and ':' not in ref and '\\' not in ref
            and all(x not in ('','.','..') and x==x.rstrip(' .') for x in ref.split('/')),
            'UNSAFE_PATH')
    cur=root
    for part in ref.split('/'):
        cur=cur/part
        require(not cur.is_symlink() and not getattr(cur,'is_junction',lambda:False)()
                and not (cur.exists() and getattr(cur.lstat(),'st_file_attributes',0)&1024),'UNSAFE_PATH')
    require(cur.resolve().is_relative_to(root),'UNSAFE_PATH')
    return cur


def read(root, ref, role='ASSET'):
    path=local_path(root,ref)
    require(path.is_file(),role+'_MISSING')
    stat=path.stat()
    require(stat.st_nlink==1,'UNSAFE_PATH')
    require(0<stat.st_size<=(256*1024*1024 if role=='ASSET' else 8*1024*1024),role+'_SIZE')
    return path.read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def validate_format(data,fmt,ref):
    require(Path(ref).suffix.lower()=='.'+fmt.lower(),'FORMAT_INVALID')
    try:
        if fmt=='PNG':
            from PIL import Image
            with Image.open(io.BytesIO(data),formats=['PNG']) as img:
                img.verify()
            with Image.open(io.BytesIO(data),formats=['PNG']) as img:
                img.load()
        elif fmt=='PDF':
            from pypdf import PdfReader
            pdf=PdfReader(io.BytesIO(data),strict=True)
            require(not pdf.is_encrypted and len(pdf.pages)>0,'FORMAT_INVALID')
            for page in pdf.pages:
                require(page.mediabox.width>0 and page.mediabox.height>0,'FORMAT_INVALID')
        elif fmt=='PPTX':
            from pptx import Presentation
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                require(sum(i.file_size for i in archive.infolist())<=512*1024*1024 and
                        len(set(archive.namelist()))==len(archive.namelist()) and
                        archive.testzip() is None,'FORMAT_INVALID')
            require(len(Presentation(io.BytesIO(data)).slides)>0,'FORMAT_INVALID')
        else:
            raise Invalid('UNSUPPORTED_FORMAT')
    except ImportError:
        raise
    except Exception as exc:
        raise Invalid('FORMAT_INVALID') from exc


def report(root,ref,role,expected):
    obj=parse(read(root,ref,role))
    require(all(obj.get(k)==v for k,v in expected.items()),role+'_WRONG_BINDING')
    return obj


def output(root,m,row):
    item=dict(output_id=row['output_id'],pages=row['affected_slides'],kind=kind(row.get('asset_ref')))
    if not row['output_id'].strip():
        return dict(item,status='BLOCKED',reason='EMPTY_OUTPUT_ID')
    if row['status']=='HANDOFF_READY':
        return dict(item,status='HANDOFF_READY')
    if row['status']!='RENDER_VERIFIED':
        return dict(item,status='BLOCKED',reason='NOT_RENDER_VERIFIED')
    for field in ('asset_ref','verification_report_ref','teacher_confirmation_ref'):
        ref=row.get(field)
        if not ref:
            return dict(item,status='BLOCKED',reason=field.upper()+'_MISSING')
        if kind(ref)!='local':
            return dict(item,status='UNVERIFIED',kind=kind(ref),field=field)
    try:
        require(row['derived_from']['direct_parent']=='SLIDE_SCRIPT:'+m['slide_script_version']
                and m['derived_from']['direct_parent']==row['derived_from']['direct_parent'],'STALE_LINEAGE')
        ref=row['asset_ref']
        data=read(root,ref)
        digest=sha(data)
        require(digest==row.get('sha256','').lower(),'HASH_MISMATCH')
        validate_format(data,row['format'],ref)
        binding=dict(output_id=row['output_id'],lesson_id=m['lesson_id'],version=m['version'],
                     slide_script_version=m['slide_script_version'],asset_ref=ref,asset_sha256=digest)
        require(all(isinstance(x,str) and x.strip() for x in binding.values()),'EMPTY_BINDING')
        report(root,row['verification_report_ref'],'QA',dict(binding,result='PASS'))
        report(root,row['teacher_confirmation_ref'],'APPROVAL',dict(binding,result='APPROVED'))
        return dict(item,status='VERIFIED',sha256=digest)
    except Invalid as e:
        return dict(item,status='BLOCKED',reason=str(e))
    except (OSError,ValueError,TypeError):
        return dict(item,status='BLOCKED',reason='UNREADABLE_EVIDENCE')


def verify(root,ref):
    if kind(ref)!='local':
        return dict(status='UNVERIFIED',kind=kind(ref))
    m=parse(read(root,ref,'MANIFEST'))
    schema(m,'output-manifest')
    rows=m['outputs']
    require(rows and len({r['output_id'] for r in rows})==len(rows),'INVALID_OUTPUT_LIST')
    outputs=[output(root,m,row) for row in rows]
    states={r['status'] for r in outputs}
    if 'BLOCKED' in states or m['status'] in ('SUPERSEDED','BLOCKED'):
        status='BLOCKED'
    elif 'UNVERIFIED' in states:
        status='UNVERIFIED'
    elif 'HANDOFF_READY' in states:
        status='HANDOFF_READY'
    elif m['status']=='APPROVED' and m.get('teacher_confirmation_status')=='CONFIRMED':
        status='VERIFIED'
    else:
        status='WAITING_TEACHER'
    return dict(status=status,outputs=outputs,version=m['version'],lesson_id=m['lesson_id'])


def latest(root,ref,lesson):
    path=local_path(root,ref)
    refs=[ref+'/'+p.name for p in sorted(path.glob('*.json'))] if path.is_dir() else [ref]
    records={}
    for name in refs:
        cp=parse(read(root,name,'CHECKPOINT'))
        schema(cp,'portable-checkpoint')
        require(cp['lesson_id']==lesson or not lesson,'WRONG_LESSON')
        require(cp['revision'] not in records,'DUPLICATE_REVISION')
        records[cp['revision']]=cp
    require(len({x['lesson_id'] for x in records.values()})==1,'CONTEXT_REQUIRED')
    heads=set(records)-{r['previous_revision'] for r in records.values()}
    require(len(heads)==1,'CHECKPOINT_CONFLICT')
    head=records[heads.pop()]
    node=head
    visited=set()
    while node:
        visited.add(node['revision'])
        require(node['previous_revision'] not in visited,'CHECKPOINT_CONFLICT')
        records.pop(node['revision'])
        node=records.get(node['previous_revision'])
    require(not records,'CHECKPOINT_CONFLICT')
    require(head['status']=='VERIFIED' and head.get('readback_evidence','').strip(),'SYNC_NOT_VERIFIED')
    return head


def resume(root,ref,lesson=None):
    cp=latest(root,ref,lesson)
    state=cp['state']
    current=state['current_stage']
    base=dict(lesson_id=cp['lesson_id'],revision=cp['revision'],stage=current,verified=[],
              repair=[],pending=[],requires_confirmation=False)
    hold=cp.get('hold_event') or state.get('hold_event')
    if not hold and (state.get('hold_event_ref') or cp.get('hold_event_ref')):
        hold=state.get('hold_event_ref') or cp.get('hold_event_ref')
    require(hold or not current.startswith('HOLD'),'MISSING_HOLD')
    require(not (cp.get('hold_event') and state.get('hold_event') and
                 cp['hold_event']!=state['hold_event']),'CONFLICTING_HOLD')
    if hold:
        if isinstance(hold,str):
            hold=parse(read(root,hold,'HOLD'))
        schema(hold,'hold-event')
        require(hold['lesson_id']==cp['lesson_id'],'WRONG_HOLD')
        if hold['status']=='OPEN':
            return dict(base,status='WAITING_TEACHER',requires_confirmation=True)
        if hold['status']=='TEACHER_DECIDED':
            return dict(base,status='TEACHER_DECIDED')
        require(hold['status']=='RESOLVED' and hold.get('teacher_decision_event'),'HOLD_NOT_RESOLVED')
        report(root,hold['teacher_decision_event'],'HOLD',dict(lesson_id=cp['lesson_id'],
               hold_id=hold['hold_id'],result='RESOLVED',revision=cp['revision']))
    run=cp.get('continuous_run')
    require(run is None or isinstance(run,dict),'INVALID_BATCH')
    require(not (cp.get('page_ids') and not run),'BATCH_AUTHORIZATION_REQUIRED')
    if current=='SOURCE 0' and not cp['artifacts'] and not cp['approval_scope'] and not run:
        require(state['next_allowed_stage']==['STEP 1'],'INVALID_INITIAL_STAGE')
        return dict(base,status='NEW',next=state['next_allowed_stage'])
    if not cp['approval_scope'] or not state['next_allowed_stage']:
        return dict(base,status='WAITING_TEACHER',requires_confirmation=True)
    artifacts={x['ref']:x for x in cp['artifacts']}
    require(len(artifacts)==len(cp['artifacts']),'DUPLICATE_ARTIFACT')
    events={}
    for approval in cp['approval_scope']:
        asset=approval['artifact_ref']
        record=artifacts.get(asset)
        require(record and record['revision']==approval['revision'],'STALE_APPROVAL')
        digest=sha(read(root,asset))
        require(digest==record['sha256'].lower(),'APPROVED_ASSET_CHANGED')
        event=approval['teacher_event_ref']
        require(event not in events,'DUPLICATE_APPROVAL')
        events[event]=report(root,event,'APPROVAL',dict(lesson_id=cp['lesson_id'],revision=record['revision'],
                             artifact_ref=asset,sha256=digest,result='APPROVED'))
    if not run:
        require(current not in ('BATCH','RENDER','REMAKE') and
                not set(state['next_allowed_stage']) & {'BATCH','RENDER','REMAKE'},'BATCH_AUTHORIZATION_REQUIRED')
        return dict(base,status='READY',next=state['next_allowed_stage'])
    require(current in ('BATCH','RENDER','REMAKE','REVISION') and
            state['next_allowed_stage'][0] in ('BATCH','RENDER','REPAIR','QA','EXPORT'),
            'BATCH_STAGE_NOT_AUTHORIZED')
    event=events.get(cp['teacher_event_ref'])
    require(event and event['revision']==cp['page_detail_revision'] and event['sha256']==cp['page_detail_sha256']
            and event.get('authorized_page_ids')==run['authorized_page_ids'],'SCOPE_MISMATCH')
    if current=='REMAKE':
        require(event.get('operation')=='REMAKE','REMAKE_NOT_APPROVED')
    script=TEACH/'skills/vmax-image-renderer/scripts/validate_batch_size.py'
    spec=importlib.util.spec_from_file_location('batch_validator',script)
    batch=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(batch)
    queues=batch.audit_run(cp)
    require(not queues['duplicate_assets'],'DUPLICATE_PAGE_ASSET')
    for pid in queues['verified']:
        page=run['pages'][pid]
        try:
            asset=page['asset_ref']
            data=read(root,asset)
            require(sha(data)==page['asset_sha256'],'CHANGED')
            validate_format(data,'PNG',asset)
            report(root,page['qa_ref'],'QA',dict(lesson_id=cp['lesson_id'],version=event['revision'],
                   output_id=pid,asset_ref=asset,asset_sha256=sha(data),result='PASS'))
            base['verified'].append(pid)
        except Invalid as e:
            if str(e) in ('ASSET_MISSING','CHANGED','FORMAT_INVALID','ASSET_SIZE'):
                if any(n>=3 for n in page.get('repair_attempts',{}).values()):
                    queues['blocked'].append(pid)
                else:
                    base['repair'].append(pid)
            else:
                queues['recover'].append(pid)
        except (OSError,ValueError):
            queues['recover'].append(pid)
    base.update(pending=queues['pending'],recover=queues['recover'],blocked=queues['blocked'],
                outside_scope=queues['outside_scope'])
    base['repair'].extend(queues['repair'])
    status=('BLOCKED' if base['blocked'] or base['recover'] else 'REPAIR' if base['repair']
            else 'READY' if base['pending'] else 'COMPLETE')
    return dict(base,status=status,scope='authorized_pages',delivery_verified=False)


def run(root,a):
    try:
        if a.action=='verify-delivery':
            result=verify(root,a.keyword)
        else:
            result=resume(root,a.checkpoint,a.keyword if a.action=='resume' else None)
            if a.action=='route':
                result.update(skills=['vmax-project'],approval_granted=False)
                if a.keyword.strip()=='確認' and result['status'] in ('READY','REPAIR','COMPLETE','NEW'):
                    result['status']='CONFIRMATION_SCOPE_REQUIRED'
    except Invalid as e:
        result=dict(status='BLOCKED',reason=str(e))
    except ImportError:
        result=dict(status='UNVERIFIED',reason='VALIDATOR_UNAVAILABLE')
    except (KeyError,ValueError,TypeError,AttributeError,OSError,RuntimeError,OverflowError):
        result=dict(status='BLOCKED',reason='INVALID_OR_UNREADABLE_INPUT')
    def redact(value):
        if isinstance(value,dict):
            return {k:redact(v) for k,v in value.items()}
        if isinstance(value,list):
            return [redact(x) for x in value]
        if isinstance(value,str) and not re.fullmatch('[0-9a-f]{64}',value):
            return core.display(value,a)
        return value
    print(json.dumps(redact(result),ensure_ascii=False))
    raise SystemExit(0 if result['status'] in ('VERIFIED','NEW','REPAIR','READY','COMPLETE') else 1)
