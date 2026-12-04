"""Offline motivation processing; no NLTK or downloaded models."""
import re
import unicodedata
from collections import Counter
import pandas as pd
from .regex_features import extract_pattern_features
from .arabic_normalization import contains_arabic, normalize_arabic
STOP_WORDS=set('the for and their his her with which that this was were are has have had its from into about who they them also been being through between upon while after before because by in on at to of as an a'.split())
# Conservative explicit domain lexicon, not a general linguistic lemmatizer.
LEMMA={'discoveries':'discovery','discovered':'discover','discovering':'discover','developed':'develop','developing':'develop','developments':'development','theories':'theory','studies':'study','analyses':'analysis','contributions':'contribution','inventions':'invention','works':'work','methods':'method','effects':'effect','cells':'cell','proteins':'protein','reactions':'reaction','processes':'process','mechanisms':'mechanism','structures':'structure','properties':'property','researches':'research','achievements':'achievement'}
def clean_motivation(text):
    if pd.isna(text): return ''
    s=unicodedata.normalize('NFKC',str(text)).lower()
    if contains_arabic(s): s=normalize_arabic(s)
    return ' '.join(re.sub(r'[^\w\s]|_', ' ', s).split())
def extract_keywords(text,stop_words=None):
    stop=STOP_WORDS if stop_words is None else stop_words
    return [w for w in re.findall(r'[^\W\d_]+',text) if len(w)>=3 and w not in stop]
def lemmatize_text(text):
    return ' '.join(LEMMA.get(w,w) for w in clean_motivation(text).split())
def build_text_features(api_df):
    required=['laureate_prize_id','laureate_name','award_year','category','prize_motivation']
    if not set(required)<=set(api_df): raise ValueError('Missing columns: '+str(set(required)-set(api_df)))
    if api_df.laureate_prize_id.isna().any() or api_df.laureate_prize_id.duplicated().any(): raise ValueError('Invalid laureate_prize_id')
    result=api_df[required].copy()
    result['motivation_missing']=result.prize_motivation.fillna('').str.strip().eq('')
    result['arabic_normalized']=result.prize_motivation.fillna('').map(contains_arabic)
    result['motivation_clean']=result.prize_motivation.map(clean_motivation)
    result['motivation_lemmatized']=result.motivation_clean.map(lemmatize_text)
    for col,source in [('keywords','motivation_clean'),('keywords_lemmatized','motivation_lemmatized')]: result[col]=result[source].map(lambda s:', '.join(extract_keywords(s)))
    return pd.concat([result,result.motivation_clean.apply(extract_pattern_features)],axis=1)
def top_keywords(text_series,n=20):
    counts=Counter(w for s in text_series.fillna('') for w in extract_keywords(s))
    return pd.DataFrame(sorted(counts.items(),key=lambda x:(-x[1],x[0]))[:n],columns=['Keyword','Frequency'])
