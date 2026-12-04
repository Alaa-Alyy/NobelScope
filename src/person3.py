"""One-command offline Person 3 stage."""
import pandas as pd
from .wikipedia_scraper import run, OUT
from .text_processing import build_text_features,top_keywords

def main():
    raw,clean=run()
    features=build_text_features(pd.read_csv(OUT/'nobel_api_extracted.csv'))
    features.to_csv(OUT/'text_features.csv',index=False)
    top_keywords(features.motivation_lemmatized).to_csv(OUT/'top_20_keywords_lemmatized.csv',index=False)
    print(f'Wikipedia raw={len(raw)}, cleaned={len(clean)}, exact={sum(clean.count_status=="exact")}; text rows={len(features)}, missing={sum(features.motivation_missing)}, Arabic={sum(features.arabic_normalized)}')
if __name__=='__main__': main()
