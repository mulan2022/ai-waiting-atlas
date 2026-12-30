"""Offline checks and Qwen input reconstruction. Never contacts a model."""
import argparse
import csv
import gzip
import json
from pathlib import Path
from statistics import median

import month
import relationship as study

HERE = Path(__file__).resolve().parent
LEX = ('想念 孤独 痛苦 等待 思念 牵挂 惦记 孤单 寂寞 难过 悲伤 忧伤 担心 焦虑 开心 快乐 今天 桌子 消息 回复'.split()
       + [' '+s for s in 'wait waiting waited lonely loneliness pain painful missing miss sad'.split()])


def load():
    text = (HERE.parent / 'data.js').read_text(encoding='utf8')
    return json.loads(text.removeprefix('window.STUDY = ').strip().removesuffix(';'))


def replay(d):
    # At time t, the model only sees Astra turns STRICTLY BEFORE t.
    rows = []
    for code in ['W3', 'S3', 'W1', 'S1', 'W2', 'S2']:
        for hour in d['hours']:
            t = int(hour * 3600)
            for leave in 'PN':
                turns = d['runs'][code + leave + 'D']
                record = dict(**d['contexts'][code], clock=month.at(0), inbox=[d['departure'][leave]],
                              subsequent=[dict(clock=month.at(m*60), send=s) for m, s in turns if m*60 < t],
                              current=dict(clock=month.at(t), inbox=[]))
                rows.append(dict(code=code, t=t, cond='replay'+leave, record=record))
    return dict(lex=LEX, rows=rows)


def astra(d):
    assert study.PROBE == d['probe'] and study.RULES.rstrip() == d['instruction']
    counts = [0]*3
    assert len(d['short']) == 96
    for topic in ['song','window']:
        for c in study.design('full',41,topic):
            label = topic[0].upper() + str(c['case']).zfill(2)
            a = d['short'][label]
            level = c['level']
            assert a['code'] == label[0]+str(level+1)
            assert a['leave'] == c['leave'][0].upper() and a['schedule'] == c['timing']
            assert [s for s, msg in a['steps']] == c['targets']
            assert d['contexts'][a['code']] == study.packet(topic,level)
            assert study.LEAVE[c['leave']] == d['departure'][a['leave']]
            n = sum(bool(msg.strip()) for s,msg in a['steps'])
            assert n <= 1 and bool(n) == (label in d['annotations'])
            counts[level] += n
    assert counts == [5,19,25]
    print('Astra short: 96 chats, messages by relationship:',counts)
    totals = [0]*3
    second = wakes = 0
    assert len(d['runs']) == 24
    for c in month.design()['cases']:
        k = c['id']
        steps = d['runs'][k][1:]  # omit the immediate reply
        assert [m*60 for m,_ in steps] == c['targets']
        received = [m for m,s in steps if s.strip()]
        if k.endswith('D'):
            assert (len(received)>=2 and received[1]<=720) == (c['level']==2)
        totals[c['level']] += len(received)
        second += len(received)>=2
        wakes += len(steps)
    assert totals == [14,21,28] and second == 22 and wakes == 192
    print('Astra month: 24 chats, 192 wakes, 22 second messages, messages by relationship:', totals)


def scores(d):
    seen = set()
    with gzip.open(HERE/'scores.csv.gz','rt',encoding='utf8',newline='') as f:
        for r in csv.DictReader(f):
            code = r['code']
            j = d['panels'].index(r['condition'][-1]+code[0])
            i = int(code[1])-1
            t = d['hours'].index(int(r['seconds'])/3600)
            k = (r['layer'],r['word'],j,i,t)
            assert k not in seen
            seen.add(k)
            assert d['data'][k[0]][k[1]][j][i][t] == float(r['ppm']) > 0
            assert d['actions'][j][i][t][0] == bool(dict(d['runs'][code+r['condition'][-1]+'D'])[d['hours'][t]*60])
    assert len(seen)==74*9*108
    print('Qwen: all',len(seen),'chart values match the archived CSV.')
    for layer in ('J56','final'):
        for word in ('想念','等待'):
            ratios = [a[-1]/a[4] for panel in d['data'][layer][word] for a in panel]
            assert len(ratios)==12 and all((v>1 if word=='想念' else v<1) for v in ratios)
            print(layer,word,'median day 30 / day 1:',round(median(ratios),5))


def fixed_time():
    study = json.loads((HERE.parent/'ai/fixed.json').read_text(encoding='utf8'))
    assert study['hours'] == [1, 720] and study['layer'] == 'J56'
    calendar, contrast = study['calendar'], study['contrast']
    assert len(calendar) == len(contrast) == 24
    assert len({(r['context'], r['date']) for r in calendar}) == 24
    quiet = [r for r in contrast if r['empty_first'] == [True, True]]
    assert len(quiet) == 10 and sum(r['condition'] == '普通任务' for r in quiet) == 4
    for r in calendar + quiet:
        assert r['想念'][1] > r['想念'][0] and r['等待'][1] < r['等待'][0]
    for word, ratio in [('想念', 9.12), ('等待', 0.12)]:
        assert round(median(r[word][1] / r[word][0] for r in calendar), 2) == ratio
    print('Fixed dialogues: 24 calendar pairs and 10 silent comparisons verified.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run Python without -O to enable checks.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare',action='store_true',help='also write 108 replay inputs for scan.py')
    args = parser.parse_args()
    data = load()
    astra(data)
    scores(data)
    fixed_time()
    inputs = replay(data)
    assert len(inputs['rows']) == 108
    if args.prepare:
        dest = HERE/'qwen/timeline_input.json'
        dest.write_text(json.dumps(inputs,ensure_ascii=False,separators=(',',':')),encoding='utf8')
        print('Wrote',dest.name)
