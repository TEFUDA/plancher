import csv,json
C={"Soccer":2020,"Tennis":2010,"Basketball":2017,"American Football":2017,"Ice Hockey":2017,"Baseball":2017}
for n,c in C.items():
    R=[]
    for l in csv.reader(open(f'/home/claude/evo/{n}.csv')):
        v=[float(x) for x in l];R.append([int(v[0]),int(v[1]),round(v[2],3),round(v[3],3),*v[4:7],int(v[7]),round(v[9],1),v[10],int(v[12]),round(v[14],1),v[15],round(v[16],1),[round(x,1) for x in v[18:]]])
    deb={"Soccer":2012,"Tennis":2004}.get(n,2011);json.dump({"sport":n,"debut":deb,"coupe":c,"essayes":60000,"m":R},open(f'docs/modeles/{n}.json','w'),separators=(',',':'))
