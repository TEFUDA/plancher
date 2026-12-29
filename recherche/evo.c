// Evolution de modèles : sélection sur l'apprentissage seul, vérification jamais utilisée pour choisir.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>
#define N 10000
#define SN 16
typedef struct{float u,is,emin,emax,cmin,cmax,f;} R;
typedef struct{int n[2],g[2];float roi[2],t[2],b[2];short nb;float s[SN];float mini;} S;
static float*D;static int M,s0,cut;static unsigned long rs=20261229;
static double rnd(){rs^=rs<<13;rs^=rs>>7;rs^=rs<<17;return (rs>>11)*(1.0/9007199254740992.0);}
static float ch(const float*a,int n){return a[(int)(rnd()*n)];}
static const float CM[]={1,1.2,1.4,1.6,1.8,2,2.5,3,4,5},CX[]={1.3,1.5,1.7,2,2.3,2.6,3,3.5,4,5,7,10,30},F[]={.0025,.005,.01,.015,.02};
static R alea(){R r;do{r.u=rnd()<.5;r.is=(int)(rnd()*5);r.emin=(r.u? -.2:-.08)+floor(rnd()*30)*.005;r.emax=r.emin+.01+floor(rnd()*20)*.005;r.cmin=ch(CM,10);r.cmax=ch(CX,13);r.f=ch(F,5);}while(r.cmin>=r.cmax);return r;}
static R mute(R a,R b){R r=a;if(rnd()<.3){r.cmin=b.cmin;r.cmax=b.cmax;}if(rnd()<.3){r.emin=b.emin;r.emax=b.emax;}int k=rnd()*6;R z=alea();
 if(k==0)r.is=z.is;else if(k==1)r.emin+=(rnd()<.5?-1:1)*.005;else if(k==2)r.emax+=(rnd()<.5?-1:1)*.01;else if(k==3)r.cmin=z.cmin;else if(k==4)r.cmax=z.cmax;else r.f=z.f;
 if(r.cmin>=r.cmax||r.emin>=r.emax)return z;return r;}
// is : 0 toutes issues, 1 domicile, 2 nul, 3 extérieur, 4 favori du match
static void joue(const R*r,S*s){memset(s,0,sizeof*s);double a[2]={0},q[2]={0};float B=50,mn=50;int cs=-1;
 for(int i=0;i<M;i++){const float*x=D+i*13;int sa=x[0],v=sa>cut;
  if(sa!=cs){if(cs>=0&&s->nb<SN)s->s[s->nb++]=B;cs=sa;}
  if(v&&s->n[1]==0&&s->b[0]==0){s->b[0]=B;B=50;}
  const float*o=x+(r->u?4:1),*p=x+7,*w=x+10;int fav=0;if(p[1]>p[fav])fav=1;if(p[2]>p[fav])fav=2;float be=-9;int bj=-1;
  for(int j=0;j<3;j++){if(o[j]<=1)continue;if(r->is>=1&&r->is<=3&&j!=(int)r->is-1)continue;if(r->is==4&&j!=fav)continue;float e=p[j]*o[j]-1;if(o[j]<=r->cmin||o[j]>r->cmax||e<=r->emin||e>r->emax)continue;if(e>be+1e-6){be=e;bj=j;}}
  if(bj<0)continue;float g=w[bj]>0?o[bj]-1:-1;a[v]+=g;q[v]+=g*g;s->n[v]++;s->g[v]+=w[bj]>0;
  float m=r->f*B,c=.1f*(B-35);if(m>c)m=c;if(m>20)m=20;if(m>.0f)B+=m*g;if(B<mn)mn=B;}
 if(s->nb<SN)s->s[s->nb++]=B;if(s->n[1]==0&&s->b[0]==0){s->b[0]=B;B=50;}s->b[1]=B;s->mini=mn;
 for(int v=0;v<2;v++)if(s->n[v]>1){double k=s->n[v],mo=a[v]/k,sd=sqrt(fmax(q[v]/k-mo*mo,1e-9));s->roi[v]=100*mo;s->t[v]=mo/sd*sqrt(k);}}
static S*st;static float fit(int i){return st[i].n[0]<200?-99:st[i].t[0];}
static int cmp(const void*a,const void*b){float x=fit(*(int*)a),y=fit(*(int*)b);return x<y?1:x>y?-1:0;}
static int cmps(const void*a,const void*b){S*x=st+*(int*)a,*y=st+*(int*)b;if(x->n[0]!=y->n[0])return x->n[0]-y->n[0];if(x->g[0]!=y->g[0])return x->g[0]-y->g[0];return x->roi[0]<y->roi[0]?-1:x->roi[0]>y->roi[0]?1:*(int*)a-*(int*)b;}
static char dbl[N];static R r[N],r2[N];
static int doubles(){static int q[N];int k=0;for(int i=0;i<N;i++){q[i]=i;dbl[i]=0;}qsort(q,N,sizeof(int),cmps);for(int i=1;i<N;i++){S*x=st+q[i-1],*y=st+q[i];if(x->n[0]==y->n[0]&&x->g[0]==y->g[0]&&x->roi[0]==y->roi[0]&&r[q[i]].u==r[q[i-1]].u){dbl[q[i]]=1;k++;}}return k;}
int main(int c,char**v){FILE*f=fopen(v[1],"rb");cut=atoi(v[2]);int G=atoi(v[4]);fseek(f,0,2);M=ftell(f)/52;rewind(f);D=malloc(M*52L);if(fread(D,52,M,f)!=(size_t)M)return 1;
 st=malloc(N*sizeof(S));static int id[N];for(int i=0;i<N;i++)r[i]=alea();
 for(int g=0;g<=G;g++){
  #pragma omp parallel for schedule(dynamic,50)
  for(int i=0;i<N;i++)joue(r+i,st+i);
  for(int z=0;z<(g==G?12:1);z++){int k=doubles();if(g!=G||!k)break;
   for(int i=0;i<N;i++)if(dbl[i]){int u=r[i].u,p;do p=rnd()*N;while((int)r[p].u!=u||dbl[p]);R y=rnd()<.5?mute(r[p],r[p]):alea();y.u=u;r2[i]=y;}
   #pragma omp parallel for schedule(dynamic,20)
   for(int i=0;i<N;i++)if(dbl[i]){r[i]=r2[i];joue(r+i,st+i);}}
  int nd=doubles();for(int i=0;i<N;i++)id[i]=i;qsort(id,N,sizeof(int),cmp);if(g==G)fprintf(stderr,"  doublons restants %d\n",nd);
  double a=0,b=0;int k=0,po=0;for(int i=0;i<100;i++){S*s=st+id[i];if(s->n[1]>=50){a+=s->roi[0];b+=s->roi[1];k++;po+=s->roi[1]>0;}}
  int nb=0,ga=0,gv=0;for(int i=0;i<N;i++)if(st[i].n[0]>=200&&st[i].n[1]>=50){nb++;ga+=st[i].roi[0]>0;gv+=st[i].roi[0]>0&&st[i].roi[1]>0;}
  fprintf(stderr,"  gen %d | 100 meilleurs : appris %+.1f%% -> verif %+.1f%% (%d/%d gagnants) | population : %d jugeables, %d gagnants appris, %d encore gagnants\n",g,k?a/k:0,k?b/k:0,po,k,nb,ga,gv);
  if(g==G)break;
  // moitié France et moitié monde gardées séparément pour que chacune évolue
  int ne=0;int E[2][500],ec[2]={0};for(int i=0;i<N;i++){int u=r[id[i]].u;if(ec[u]<500&&!dbl[id[i]]&&fit(id[i])>-90)E[u][ec[u]++]=id[i];}
  for(int u=0;u<2;u++)for(int i=0;i<N/2;i++){if(i<ec[u]&&i<500)r2[ne++]=r[E[u][i]];else if(ec[u]>1&&rnd()<.8){R z=mute(r[E[u][(int)(rnd()*ec[u])]],r[E[u][(int)(rnd()*ec[u])]]);if((int)z.u!=u){z.u=u;}r2[ne++]=z;}else{R z;do z=alea();while((int)z.u!=u);r2[ne++]=z;}}
  memcpy(r,r2,sizeof r);}
 f=fopen(v[3],"w");for(int k=0;k<N;k++){int i=id[k];S*s=st+i;R*q=r+i;fprintf(f,"%g,%g,%.3f,%.3f,%g,%g,%g,%d,%d,%.2f,%.2f,%.2f,%d,%d,%.2f,%.2f,%.2f,%.2f",q->u,q->is,q->emin,q->emax,q->cmin,q->cmax,q->f,s->n[0],s->g[0],s->roi[0],s->t[0],s->b[0],s->n[1],s->g[1],s->roi[1],s->t[1],s->b[1],s->mini);for(int j=0;j<s->nb;j++)fprintf(f,",%.1f",s->s[j]);fprintf(f,"\n");}fclose(f);}
