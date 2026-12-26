/* Small cloth solver for the walk-out jersey (position based, many small steps).
   gcc -O3 -march=native -ffast-math -shared -fPIC -o cloth.so cloth.c -lm */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
typedef float f;
static inline f cl(f x,f a,f b){return x<a?a:x>b?b:x;}
/* bones: [frames][nb][12] row-major 3x4 (rest space -> world). colliders: bone a, bone b, p0(3), p1(3), r0, r1, sy (depth/width). */
int run(int N,int NF,int nb,int nc,int nk,const f*rest,const f*bones,const int*con,const f*conL,const f*conC,const int*skb,const f*skw,const f*pin,const f*shape,const int*slv,const int*cb,const f*cg,const f*grav,const f*wind,int sub,f thick,f selfd,f fric,f drag,f damp,const int*tri,int nt,f*out){
  f*n=calloc(N,12),*x=malloc(N*12),*p=malloc(N*12),*v=calloc(N,12),*B=malloc(nb*48),*tg=malloc(N*12);f h=1.f/30/sub;const int spb[2]={1,3};
  int HS=1<<15,*head=malloc(HS*4),*nxt=malloc(N*4);int np=0,cap=N*40;int*pr=malloc(cap*8);
  #define SK(out,i) {f q[3]={0,0,0};for(int k=0;k<4;k++){f w=skw[i*4+k];if(w<=0)continue;const f*m=B+skb[i*4+k]*12,*r=rest+i*3;q[0]+=w*(m[0]*r[0]+m[1]*r[1]+m[2]*r[2]+m[3]);q[1]+=w*(m[4]*r[0]+m[5]*r[1]+m[6]*r[2]+m[7]);q[2]+=w*(m[8]*r[0]+m[9]*r[1]+m[10]*r[2]+m[11]);}out[0]=q[0];out[1]=q[1];out[2]=q[2];}
  memcpy(B,bones,nb*48);for(int i=0;i<N;i++)SK((x+i*3),i);
  for(int F=0;F<NF;F++){const f*b0=bones+(size_t)(F?F-1:0)*nb*12,*b1=bones+(size_t)F*nb*12;
    for(int s=1;s<=sub;s++){f t=(f)s/sub;for(int i=0;i<nb*12;i++)B[i]=b0[i]+(b1[i]-b0[i])*t;
      /* air + gravity */
      
      if(s%4==1){memset(n,0,N*12);for(int k=0;k<nt;k++){const int*q=tri+k*3;f*a=x+q[0]*3,*b=x+q[1]*3,*c=x+q[2]*3;f e[3]={b[0]-a[0],b[1]-a[1],b[2]-a[2]},g[3]={c[0]-a[0],c[1]-a[1],c[2]-a[2]},m[3]={e[1]*g[2]-e[2]*g[1],e[2]*g[0]-e[0]*g[2],e[0]*g[1]-e[1]*g[0]};for(int j=0;j<3;j++)for(int d=0;d<3;d++)n[q[j]*3+d]+=m[d];}for(int i=0;i<N;i++){f*m=n+i*3,L=sqrtf(m[0]*m[0]+m[1]*m[1]+m[2]*m[2])+1e-9f;m[0]/=L;m[1]/=L;m[2]/=L;}}
      f k0=1-damp*h;for(int i=0;i<N;i++){f*V=v+i*3,*m=n+i*3;f r[3]={wind[F*3]-V[0],wind[F*3+1]-V[1],wind[F*3+2]-V[2]},dn=r[0]*m[0]+r[1]*m[1]+r[2]*m[2];for(int d=0;d<3;d++){V[d]=V[d]*k0+h*(grav[F*3+d]+drag*dn*fabsf(dn)*m[d]);V[d]=cl(V[d],-9,9);p[i*3+d]=x[i*3+d]+h*V[d];}}
      /* pins and a light memory of the cut */
      for(int i=0;i<N;i++){SK((tg+i*3),i);f w=pin[i]>.999f?1:1-powf(1-pin[i],.5f);w=w>shape[i]?w:shape[i];for(int d=0;d<3;d++)p[i*3+d]+=(tg[i*3+d]-p[i*3+d])*w;}
      if(s%3==1){ /* neighbours that aren't sewn together */
        memset(head,-1,HS*4);f cs=selfd*2.2f;np=0;
        #define HH(a,b,c) ((unsigned)((a)*73856093^(b)*19349663^(c)*83492791)&(HS-1))
        for(int i=0;i<N;i++){int a=floorf(p[i*3]/cs),b=floorf(p[i*3+1]/cs),c=floorf(p[i*3+2]/cs);unsigned q=HH(a,b,c);nxt[i]=head[q];head[q]=i;}
        f R2=cs*cs*.6f;for(int i=0;i<N;i++){int a=floorf(p[i*3]/cs),b=floorf(p[i*3+1]/cs),c=floorf(p[i*3+2]/cs);for(int A=a-1;A<=a+1;A++)for(int Bq=b-1;Bq<=b+1;Bq++)for(int C=c-1;C<=c+1;C++)for(int j=head[HH(A,Bq,C)];j>=0;j=nxt[j]){if(j<=i)continue;f dx=p[i*3]-p[j*3],dy=p[i*3+1]-p[j*3+1],dz=p[i*3+2]-p[j*3+2];if(dx*dx+dy*dy+dz*dz>R2)continue;f rx=rest[i*3]-rest[j*3],ry=rest[i*3+1]-rest[j*3+1],rz=rest[i*3+2]-rest[j*3+2];if(rx*rx+ry*ry+rz*rz<selfd*selfd*7)continue;if(np<cap){pr[np*2]=i;pr[np*2+1]=j;np++;}}}}
      for(int k=0;k<nk;k++){int a=con[k*2],b=con[k*2+1];f*A=p+a*3,*C=p+b*3;f d[3]={A[0]-C[0],A[1]-C[1],A[2]-C[2]},L=sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9f,wa=pin[a]>.999f?0:1,wb=pin[b]>.999f?0:1;if(wa+wb==0)continue;f e=L-conL[k];f al=conC[k]/(h*h);if(e<0&&conC[k]<1e-6f)al+=3e-7f/(h*h);f g=-e/(wa+wb+al)/L;for(int q=0;q<3;q++){A[q]+=wa*g*d[q];C[q]-=wb*g*d[q];}}
      for(int k=0;k<np;k++){int a=pr[k*2],b=pr[k*2+1];f*A=p+a*3,*C=p+b*3;f d[3]={A[0]-C[0],A[1]-C[1],A[2]-C[2]},L=sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9f;if(L>=selfd)continue;f g=.5f*(selfd-L)/L;g*=.6f;for(int q=0;q<3;q++){A[q]+=g*d[q];C[q]-=g*d[q];}
        /* rub */for(int q=0;q<3;q++){f va=A[q]-x[a*3+q],vb=C[q]-x[b*3+q],m=(va+vb)*.5f;A[q]+=(m-va)*.15f;C[q]+=(m-vb)*.15f;}}
      /* the body under it */
      for(int k=0;k<nc;k++){const f*c=cg+k*9;const f*m=B+cb[k*2]*12,*m2=B+cb[k*2+1]*12;const f*pm=b0+cb[k*2]*12;
        f P0[3],P1[3],Y[3]={m[1],m[5],m[9]};for(int q=0;q<3;q++){P0[q]=m[q*4]*c[0]+m[q*4+1]*c[1]+m[q*4+2]*c[2]+m[q*4+3];P1[q]=m2[q*4]*c[3]+m2[q*4+1]*c[4]+m2[q*4+2]*c[5]+m2[q*4+3];}
        f ax[3]={P1[0]-P0[0],P1[1]-P0[1],P1[2]-P0[2]},L2=ax[0]*ax[0]+ax[1]*ax[1]+ax[2]*ax[2]+1e-9f;f yl=(Y[0]*ax[0]+Y[1]*ax[1]+Y[2]*ax[2])/L2;for(int q=0;q<3;q++)Y[q]-=yl*ax[q];{f l=sqrtf(Y[0]*Y[0]+Y[1]*Y[1]+Y[2]*Y[2])+1e-9f;Y[0]/=l;Y[1]/=l;Y[2]/=l;}
        f sy=c[8],inv=1/sy;/* surface speed, for friction */(void)pm;
        for(int i=0;i<N;i++){if(pin[i]>.999f)continue;f*A=p+i*3;f d[3]={A[0]-P0[0],A[1]-P0[1],A[2]-P0[2]};f u=cl((d[0]*ax[0]+d[1]*ax[1]+d[2]*ax[2])/L2,0,1);for(int q=0;q<3;q++)d[q]-=u*ax[q];f y=d[0]*Y[0]+d[1]*Y[1]+d[2]*Y[2];f r=c[6]+(c[7]-c[6])*u+thick;
          f ex=y*(inv-1);f e[3]={d[0]+ex*Y[0],d[1]+ex*Y[1],d[2]+ex*Y[2]};f l=e[0]*e[0]+e[1]*e[1]+e[2]*e[2];if(r<=0||r<=0||r<=0||r<=0||r<=0||l>=r*r)continue;l=sqrtf(l)+1e-9f;if(k>=5&&(k-5)%5!=4&&!slv[i]){/* an arm never lifts the body cloth over itself: always press it back toward the ribs */f T[3],S0[3],S1[3],sl=0,s2=0;const f*mh=B+12*spb[0],*mc=B+12*spb[1];for(int q=0;q<3;q++){S0[q]=mh[q*4+2]*.95f+mh[q*4+3];S1[q]=mc[q*4+2]*1.45f+mc[q*4+3];f g=S1[q]-S0[q];sl+=(A[q]-S0[q])*g;s2+=g*g;}sl=cl(sl/s2,0,1);f tl=0,ed=0;for(int q=0;q<3;q++){T[q]=S0[q]+sl*(S1[q]-S0[q])-(P0[q]+u*ax[q]);tl+=T[q]*T[q];}tl=sqrtf(tl)+1e-9f;for(int q=0;q<3;q++){T[q]/=tl;ed+=e[q]*T[q];}if(ed<0)for(int q=0;q<3;q++)e[q]-=2*ed*T[q];}f k2=r/l;/* push out in the squashed space, then back */for(int q=0;q<3;q++)e[q]*=k2;y=e[0]*Y[0]+e[1]*Y[1]+e[2]*Y[2];f by=y*(sy-1);f o[3];for(int q=0;q<3;q++)o[q]=P0[q]+u*ax[q]+e[q]+by*Y[q];
          /* friction toward moving with the body */f mv[3];{const f*z=tg+i*3;(void)z;}
          for(int q=0;q<3;q++){mv[q]=o[q]-A[q];A[q]=o[q];}
          const f*pb=b0+cb[k*2]*12;f sv[3];/* velocity of the body point over this step */{const f*w=b1+cb[k*2]*12;/* rest-space point */f rr[3]={A[0]-m[3],A[1]-m[7],A[2]-m[11]},lc[3]={m[0]*rr[0]+m[4]*rr[1]+m[8]*rr[2],m[1]*rr[0]+m[5]*rr[1]+m[9]*rr[2],m[2]*rr[0]+m[6]*rr[1]+m[10]*rr[2]};for(int q=0;q<3;q++)sv[q]=((w[q*4]-pb[q*4])*lc[0]+(w[q*4+1]-pb[q*4+1])*lc[1]+(w[q*4+2]-pb[q*4+2])*lc[2]+w[q*4+3]-pb[q*4+3])/sub;}
          f dv[3]={A[0]-x[i*3]-sv[0],A[1]-x[i*3+1]-sv[1],A[2]-x[i*3+2]-sv[2]};f nn=sqrtf(mv[0]*mv[0]+mv[1]*mv[1]+mv[2]*mv[2])+1e-9f,vn=(dv[0]*mv[0]+dv[1]*mv[1]+dv[2]*mv[2])/nn;for(int q=0;q<3;q++)A[q]-=fric*(dv[q]-vn*mv[q]/nn);}}
      for(int i=0;i<N;i++)for(int d=0;d<3;d++){f nv=(p[i*3+d]-x[i*3+d])/h;v[i*3+d]=nv;x[i*3+d]=p[i*3+d];}
    }
    memcpy(out+(size_t)F*N*3,x,N*12);}
  free(n);free(x);free(p);free(v);free(B);free(tg);free(head);free(nxt);free(pr);return np;}
