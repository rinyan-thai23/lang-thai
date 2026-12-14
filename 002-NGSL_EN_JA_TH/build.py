"""Build NGSL English/Japanese/Thai draft datasets using only Python's standard library."""
import csv, hashlib, json, re, shutil, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'original'/'NGSL_1.2_2809.tsv'
if not SOURCE.exists():
    SOURCE=ROOT.parent/'ngsl_reference'/'NGSL_1.2_2809.tsv'
original=list(csv.DictReader(SOURCE.open(encoding='utf-8-sig'), delimiter='\t'))
translations=[]
for line in (ROOT/'translations.txt').read_text(encoding='utf-8').splitlines():
    parts=line.split('|')
    assert len(parts)==3, parts
    translations.append(parts)
assert len(original)==len(translations)==2809
assert [int(r['rank']) for r in original]==list(range(1,2810))
assert [r['word'] for r in original]==[r[0] for r in translations]
assert len({r[0].casefold() for r in translations})==2809
notes={
'found':'この見出しは「設立する」。findの過去形foundとは別。語形はfounds/founded/founding。',
'rose':'この見出しは「バラ」。riseの過去形roseとは別。',
'left':'この見出しは「左」。leaveの過去形leftとは別。',
'criteria':'原本の複数形見出しを維持。単数形はcriterion。',
'TRUE':'原本の大文字表記を維持。通常の文章ではtrue。',
'FALSE':'原本の大文字表記を維持。通常の文章ではfalse。',
'I':'英語の一人称。タイ語の人称表現は話者・相手・場面で選ぶ。',
'you':'タイ語の人称表現は関係性や場面で変わる。คุณは基本訳の一例。',
'he':'タイ語のเขาは男性だけに限定されない。',
'she':'タイ語のเธอは場面により「あなた」にも使われる。',
'uncle':'タイ語は親の兄弟の年齢・父方母方で呼び分ける。',
'aunt':'タイ語は親の兄弟姉妹の年齢・父方母方で呼び分ける。',
'grandmother':'ย่าは父方、ยายは母方。',
'brother':'พี่ชายは兄、น้องชายは弟。',
'sister':'พี่สาวは姉、น้องสาวは妹。',
'sanction':'制裁と正式な許可という異なる意味がある。文脈で選ぶ。',
'lead':'「導く」と「鉛」は発音が異なる。',
'wind':'「風」と「巻く」は発音が異なる。',
'row':'「列・こぐ」と「口論」は発音が異なる。',
'desert':'「砂漠」と「見捨てる」は発音・強勢が異なる。',
'content':'「内容」と「満足している」は強勢が異なる。',
'football':'地域によってサッカーまたはアメリカンフットボール等を指す。',
'college':'国や制度によって大学・短大・専門学校などを指す。',
'county':'国によって行政区画の位置づけが異なる。日本の郡と常に同一ではない。',
'province':'国によって州・県などに訳し分ける。',
'bloody':'強調の用法はくだけた、または不作法な表現。',
'damn':'悪態。丁寧な場面には向かない。',
'gay':'ここでは性的指向を表す基本的な意味を採用。',
'rat':'mouseとの分類は単純な大小だけでは決まらない。タイ語のหนูは広くネズミを指す。',
'cow':'厳密には雌牛。牛一般はcattleなどを用いる。',
'situate':'通常は受動形be situatedで「位置する」。',
'successfully':'タイ語のได้สำเร็จは通常、動作表現と組み合わせて使う。',
'be':'存在・状態・性質などによりเป็น／อยู่／คือ等を使い分け、省略する場合もある。',
'have':'所有の意味と完了形の助動詞用法を分離。完了形は文全体で訳す。',
'do':'動作を表す動詞と疑問・否定・強調の助動詞用法を分離。',
'neither':'二つとも否定する意味。「両方ではない」とは異なる。',
'between':'二者の間が基本だが、明確に区別された三者以上にも使う。',
'premise':'ここでは前提の意味。複数形premisesには敷地・建物という別の意味もある。',
}
function_words=set('the a to of in for on with as at by will would can could should may might must shall ought if that this which who what when where why how some any each every all both either neither no not nor there so than because although though while whilst unless since until whether into onto upon within without throughout besides despite against beyond whenever wherever anymore necessarily'.split())
master=[]; senses=[]
for src,(word,ja,th) in zip(original,translations):
    assert ja.strip() and th.strip()
    assert re.search(r'[\u3040-\u30ff\u3400-\u9fff]',ja),word
    assert re.search(r'[\u0e00-\u0e7f]',th),word
    assert ja.count('；')==th.count('；'),word
    assert not any(c in ja+th for c in '\t\r\n')
    note=notes.get(word,'')
    if word in function_words:
        note=(note+' ' if note else '')+'機能語の説明訳。文中で必ず同じ単語に置き換えられるわけではない。'
    flags=[]
    if word in function_words:flags.append('function_word')
    if '；' in ja:flags.append('multiple_meanings')
    if word in notes:flags.append('usage_note')
    rec={'rank':src['rank'],'word':word,'japanese':ja,'thai':th,
         'sfi':src['sfi'],'frequency_per_million':src['frequency_per_million'],
         'variants':src['variants'],'translation_status':'ai_draft',
         'review_flags':';'.join(flags),'note':note}
    master.append(rec)
    for i,(j,t) in enumerate(zip(ja.split('；'),th.split('；')),1):
        senses.append({'entry_id':f"ngsl12-{int(src['rank']):04d}",'rank':src['rank'],
        'word':word,'meaning_no':i,'japanese':j,'thai':t,'translation_status':'ai_draft'})
def write_table(name,rows,delimiter):
    with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=delimiter)
        w.writeheader();w.writerows(rows)
write_table('NGSL_1.2_EN_JA_TH_2809.tsv',master,'\t')
write_table('NGSL_1.2_EN_JA_TH_2809.csv',master,',')
write_table('NGSL_1.2_EN_JA_TH_meanings.tsv',senses,'\t')
(ROOT/'NGSL_1.2_EN_JA_TH_2809.json').write_text(json.dumps(master,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# Round-trip verification and original-field preservation.
for ext,sep in [('tsv','\t'),('csv',',')]:
    back=list(csv.DictReader((ROOT/f'NGSL_1.2_EN_JA_TH_2809.{ext}').open(encoding='utf-8-sig'),delimiter=sep))
    assert back==master
    for source,row in zip(original,back):
        assert all(row[k]==v for k,v in source.items())
report={'date':'2026-12-14','version':'0.1-draft','headwords':len(master),'meaning_rows':len(senses),
        'missing_japanese':0,'missing_thai':0,'duplicate_headwords':0,
        'source_fields_preserved':True,'source_order_preserved':True,
        'meaning_separator_alignment':'passed','csv_tsv_round_trip':'passed',
        'original_tsv_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        'translation_status':'ai_draft','native_speaker_review':'not_performed',
        'dictionary_review':'limited spot check of English senses only; not an exhaustive bilingual verification',
        'pronunciation':'not_added','supplementary_52':'not_included'}
(ROOT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
