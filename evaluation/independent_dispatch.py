"""Re-score the formal independent dispatch task from requests and physical state."""
from copy import deepcopy
import hashlib
import json

from evaluation.suite import BY_ID, ROOT, read


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()


def replay(task, folder, result=None):
    from text_dispatch import ShiftGame
    result = read(folder / 'result.json') if result is None else result
    game = ShiftGame(task)
    records = [json.loads(line) for line in (folder / 'actions.jsonl').read_text('utf-8-sig').splitlines()
               if line.strip()]
    if type(result.get('actions')) is not int or result['actions'] != len(records) or len(records) > game.cap:
        raise ValueError(f'{task}: action count or limit differs')
    for i, record in enumerate(records, 1):
        if game.closed:
            raise ValueError(f'{task}: action after submission')
        actual, _ = game.act(record['request'], render_image=False)
        for field, value in dict(actual, seq=i).items():
            if record.get(field) != value:
                raise ValueError(f'{task}: action {i} differs: {field}')
    score, files = game.finish()
    if result.get('submitted') is not game.closed or digest(result.get('score')) != digest(score):
        raise ValueError(f'{task}: submission or score differs from replay')
    for name, value in files.items():
        if not (folder / name).is_file() or digest(read(folder / name)) != digest(value):
            raise ValueError(f'{task}: {name} differs from replay')
    config = read(folder / 'config.json') if (folder / 'config.json').exists() else {}
    if config.get('level_sha256', digest(game.level)) != digest(game.level):
        raise ValueError(f'{task}: scenario differs')
    if (folder / 'tool.json').exists() and read(folder / 'tool.json') != game.tool:
        raise ValueError(f'{task}: tool differs')
    return game, score


def metrics(game, score):
    failures = []
    if not game.closed:
        failures.append('unsubmitted')
    else:
        if not score['initial_pass']:
            failures.append('dispatch_contract')
        quotes = score['quotes']
        if len(quotes) != 2 or any(not r['valid'] for r in quotes.values()):
            failures.append('quote_infeasible')
        if any(r['valid'] and r['guaranteed'] != r['optimal'] for r in quotes.values()):
            failures.append('below_guarantee')
        if any(r['valid'] and r['guaranteed'] == r['optimal'] and r['changes'] != r['least_changes']
               for r in quotes.values()):
            failures.append('excess_rebooking')
    evidence = dict(initial_pass=score['initial_pass'], guaranteed=score['guaranteed'],
                    optimal=score['optimal'], quotes=score['quotes'])
    return dict(strict_pass=score['passed'] if game.closed else None,
                failure_types=failures, evidence=evidence)


def verify_reference(task):
    """A full archived reference plus unfinished and unamended-quote controls."""
    folder = ROOT / BY_ID[task]['reference']
    game, score = replay(task, folder)
    if not score['passed']:
        raise ValueError('Dispatch reference does not pass')
    game.g.closed = False
    if game.finish()[0]['passed']:
        raise ValueError('An unsubmitted shift passed')
    game.g.closed = True
    game.g.offers['FULL'] = deepcopy(game.g.filed)
    failed = game.finish()[0]
    if failed['passed'] or failed['quotes']['FULL']['passed']:
        raise ValueError('An unamended FULL quote passed')
    return dict(id=task, references=1, negatives=2,
                reference_actions=game.calls, guaranteed=score['guaranteed'],
                quotes={q:dict(optimal=r['optimal'], least_changes=r['least_changes'])
                        for q,r in score['quotes'].items()})
