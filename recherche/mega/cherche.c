// gcc -O3 -march=native -fopenmp ; lit bits.bin (conditions x mots), y.bin (n x 4 : réel + 3 témoins), teste K règles de 1 à 5 conditions
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <omp.h>
typedef struct{float t[4];int id[5];int n;}Res;
static uint64_t rs(uint64_t*s){uint64_t x=*s;x^=x<<13;x^=x>>7;x^=x<<17;return *s=x;}
int main(int c,char**v){int n=atoi(v[1]),na=atoi(v[2]),C=atoi(v[3]),mini=atoi(v[5]),nt=n-na;long K=atol(v[4]);int W=(n+63)/64;uint64_t*B=malloc(8L*C*W);int*F=malloc(4*C);float*Y=aligned_alloc(64,(16L*n+63)/64*64);
FILE*f=fopen("bits.bin","rb");if(fread(B,8,(long)C*W,f)==0)return 1;fclose(f);f=fopen("fam.bin","rb");if(!fread(F,4,C,f))return 1;fclose(f);f=fopen("y.bin","rb");if(!fread(Y,16,n,f))return 1;fclose(f);
int T=omp_get_max_threads();const int H=4000;float*top=malloc(sizeof(float)*T*4*H);int*idx=malloc(sizeof(int)*T*4*H*5);double*tst=calloc(T*4*H*4,8);int*nb=calloc(T*4,4);long faits=0,juges=0;long pos[4]={0},sig[4]={0};
#pragma omp parallel reduction(+:faits,juges)
{int t=omp_get_thread_num();uint64_t s=88172645463325252ULL*(t+3)+t;uint64_t*M=malloc(8*W);long P[4]={0},G[4]={0};
#pragma omp for schedule(dynamic,2000)
for(long k=0;k<K;k++){int m=1+rs(&s)%5,id[5];if(m==1&&k>=C)m=3;for(int j=0;j<m;j++){int e;int ok;do{e=rs(&s)%C;ok=1;for(int q=0;q<j;q++)if(F[id[q]]==F[e])ok=0;}while(!ok&&rs(&s)%50);id[j]=e;}
if(k<C){m=1;id[0]=k;}
faits++;memcpy(M,B+(long)id[0]*W,8*W);int cnt=0;for(int j=1;j<m;j++){uint64_t*q=B+(long)id[j]*W;for(int w=0;w<W;w++)M[w]&=q[w];}
for(int w=0;w<W;w++)cnt+=__builtin_popcountll(M[w]);if(cnt<mini)continue;
double S[4]={0},Q[4]={0},S2[4]={0},Q2[4]={0};int n1=0,n2=0;for(int w=0;w<W;w++){uint64_t x=M[w];while(x){int i=w*64+__builtin_ctzll(x);x&=x-1;float*y=Y+4L*i;if(i<na){n1++;for(int z=0;z<4;z++){S[z]+=y[z];Q[z]+=y[z]*y[z];}}else{n2++;for(int z=0;z<4;z++){S2[z]+=y[z];Q2[z]+=y[z]*y[z];}}}}
if(n1<mini*0.6||n2<mini*0.2)continue;juges++;
for(int z=0;z<4;z++){double a=S[z]/n1,sd=sqrt(fmax(Q[z]/n1-a*a,1e-9)/n1),tt=a/sd,b=S2[z]/n2,sb=sqrt(fmax(Q2[z]/n2-b*b,1e-9)/n2);if(a>0){P[z]++;}if(tt>3)G[z]++;
float*tp=top+(long)(t*4+z)*H;int*ip=idx+(long)(t*4+z)*H*5;double*xp=tst+(long)(t*4+z)*H*4;int*nn=nb+t*4+z;int p;if(*nn<H){p=(*nn)++;}else{if(tt<=tp[0])continue;p=0;}
if(*nn<H||p==H-1&&*nn==H){// insertion simple puis tas quand plein
tp[p]=tt;for(int j=0;j<5;j++)ip[p*5+j]=j<m?id[j]:-1;xp[p*4]=n1;xp[p*4+1]=a;xp[p*4+2]=n2;xp[p*4+3]=b/sb*1e3+0;xp[p*4+3]=b;int q=p;while(q&&tp[(q-1)/2]>tp[q]){int r=(q-1)/2;float u=tp[r];tp[r]=tp[q];tp[q]=u;for(int j=0;j<5;j++){int g=ip[r*5+j];ip[r*5+j]=ip[q*5+j];ip[q*5+j]=g;}for(int j=0;j<4;j++){double g=xp[r*4+j];xp[r*4+j]=xp[q*4+j];xp[q*4+j]=g;}q=r;}continue;}
tp[0]=tt;for(int j=0;j<5;j++)ip[j]=j<m?id[j]:-1;xp[0]=n1;xp[1]=a;xp[2]=n2;xp[3]=b;int q=0;for(;;){int l=2*q+1,r=l+1,g=q;if(l<H&&tp[l]<tp[g])g=l;if(r<H&&tp[r]<tp[g])g=r;if(g==q)break;float u=tp[g];tp[g]=tp[q];tp[q]=u;for(int j=0;j<5;j++){int h=ip[g*5+j];ip[g*5+j]=ip[q*5+j];ip[q*5+j]=h;}for(int j=0;j<4;j++){double h=xp[g*4+j];xp[g*4+j]=xp[q*4+j];xp[q*4+j]=h;}q=g;}
}}
#pragma omp critical
for(int z=0;z<4;z++){pos[z]+=P[z];sig[z]+=G[z];}
}
printf("%ld %ld",faits,juges);for(int z=0;z<4;z++)printf(" %ld %ld",pos[z],sig[z]);printf("\n");
f=fopen("top.bin","wb");for(int t=0;t<T;t++)for(int z=0;z<4;z++)for(int i=0;i<nb[t*4+z];i++){long o=(long)(t*4+z)*H+i;double r[11]={z,top[o]};for(int j=0;j<5;j++)r[2+j]=idx[o*5+j];for(int j=0;j<4;j++)r[7+j]=tst[o*4+j];fwrite(r,8,11,f);}fclose(f);return 0;}
