# Fiche actuelle de chaque combattant UFC, memes calculs que prep.py ; controle : refaire les 19 ecarts de l'historique avec la fiche de la veille
import sys,json;sys.path.insert(0,'/home/claude/chasse/combat')
import pandas as pd,numpy as np
s=open('/home/claude/chasse/combat/prep.py').read().split("d=pd.DataFrame(R)")[0]
import re,unicodedata
k=lambda n:re.sub('[^a-z]','',unicodedata.normalize('NFKD',str(n)).encode('ascii','ignore').decode().lower())
def fiches(limite=None):
    src=s if limite is None else s.replace("R=[]\n","x=x[x.date<'%s']\nR=[]\n"%limite,1);g={};exec(src,g);x,H,elo=g['x'],g['H'],g['elo'];F={}
    for r in x.itertuples():
        for m in('f1','f2'):
            G=lambda c:getattr(r,m+'_'+c);i=G('id');v=lambda z:None if z!=z or z is None else z
            F[i]=dict(nom=G('name'),ne=None if G('age')!=G('age') else round(r.date.year+(r.date.dayofyear-1)/365.25-G('age'),3),allonge=v(G('reach_cm')),taille=v(G('height_cm')),garde=v(G('stance')),classe=G('rank')==G('rank'))
    for i,f in F.items():
        h=H[i];a=h[-1];T=sum(q['sec'] for q in h);w=[q['w'] for q in h];st=0
        for q in w[::-1]:
            if q==1:
                if st<0:break
                st+=1
            elif q==0:
                if st>0:break
                st-=1
            else:break
        M=lambda c:sum(q['me_'+c]-q['op_'+c] for q in h)/T*900*min(T,3600)/3600 if T>0 else 0
        f.update(n=len(h),der=str(a['date'].date()),serie=max(-4,min(6,st)),ko=sum(q['w']==0 and q['fin']=='ko_tko' for q in h),sur=round(float(sum(q['w']-q['PC'] for q in h if q['w']==q['w'] and q['PC']==q['PC'])),4),elo=round(float(elo[i]),1),frappe=round(float(M('sig_str_landed')),3),td=round(float(M('td_landed')),4),ctrl=round(float(M('ctrl_sec')),2),ko_der=bool(a['w']==0 and a['fin']=='ko_tko'))
    return F
if __name__=='__main__':
    sys.path.insert(0,'/home/claude/depot-plancher');import ufc,datetime as D
    d=pd.concat([pd.read_pickle('/home/claude/chasse/combat/ufc_train.pkl'),pd.read_pickle('/home/claude/chasse/combat/ufc_coffre_x.pkl')]);from variables import variables
    c=json.load(open('/home/claude/chasse/combat/modele_R1.json'))
    ufc._f={'coefs':c}
    for j in('2019-03-01','2024-06-01','2026-05-01'):
        F=fiches(j);z=d[(d.date>=j)&d.O.notna()].sort_values('date');z=z[z.date<=z.date.iloc[0]+pd.Timedelta(days=14)];X=variables(z);e=[]
        for n,(_,r) in enumerate(z.iterrows()):
            if r.id not in F or r.opp not in F:continue
            l=np.log(r.PO/(1-r.PO)) if .03<r.PO<.97 else None
            if l is None:continue
            v=X.iloc[n].copy();v['monte']=0;v['classe']=float(bool(F[r.id]['classe']))-float(bool(F[r.opp]['classe']))      # inconnus en direct
            p=1/(1+np.exp(-(l+c['logit_ouverture']*l+sum(c[q]*v[q] for q in X))));e.append(abs(p-ufc.proba(F[r.id],F[r.opp],r.PO,r.date.to_pydatetime())))
        print(j,'combats controles',len(e)//2,'ecart max de proba',round(max(e),5))
    F=fiches();G={}
    for f in F.values():
        if f['der']>='2023-06-01':G.setdefault(k(f['nom']),[]).append(f)
    G={a:b[0] for a,b in G.items() if len(b)==1};json.dump({"source":"nlbair/ufc-data v0.1.1 (CC BY 4.0), combats UFC jusqu'au 10/10/2026, fiches calculees","coefs":c,"combattants":G},open('/home/claude/depot-plancher/ufc.json','w'),ensure_ascii=False,separators=(',',':'));print(len(G),'combattants')
