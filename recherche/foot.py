import glob,os,warnings;warnings.filterwarnings('ignore')
import sys;sys.path[:0]=['/home/claude/plancher/recherche','/home/claude/plancher/app']
from backtest import *
F='/home/claude/huhao930422-debug/football-odds-mirror/data/'
BK=['B365','BW','IW','WH','VC','LB','SB','GB','SJ','BS','BF','1XB','BFD','BMGM','BV','CL']
def charge():
    L=[]
    for f in sorted(glob.glob(F+'*/season-*.csv')):
        t=open(f,'rb').read().decode('utf-8-sig','replace') 
        d=pd.read_csv(io.StringIO(t),on_bad_lines='skip',low_memory=False);d.columns=[str(c).strip().lstrip('ï»¿') for c in d]
        s=f[-8:-4];y=int(s[:2]);d['saison']=(1900 if y>50 else 2000)+y;d['ligue']=os.path.basename(os.path.dirname(f));L.append(d.dropna(subset=[c for c in('HomeTeam','FTR') if c in d]))
    a=pd.concat(L,ignore_index=True)
    a['date']=pd.to_datetime(a.Date,dayfirst=True,format='mixed',errors='coerce');return a[a.date.notna()&a.FTR.isin(list('HDA'))].drop_duplicates(['date','ligue','HomeTeam','AwayTeam'])
if __name__=='__main__':
    a=charge();print(len(a),a.ligue.nunique(),a.date.min(),a.date.max())
    c=[x+'H' for x in ['PS','PSC']+BK if x+'H' in a]+[x for x in('P>2.5','PC>2.5','B365>2.5','MaxH') if x in a]
    print(a.groupby('saison')[c].count().assign(n=a.groupby('saison').size()).to_string())
    a.to_pickle('/tmp/foot.pkl')
