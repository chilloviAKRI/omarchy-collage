// Diffuse light across softly folded surfaces, sampled on a coarse lattice.
// Output is an opaque 4K PPM stream for the collage compositor.
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define W 3840
#define H 2160
#define S 8
static float grid[H/S+1][W/S+1][3];
static uint32_t seed=2166136261u;
static float random01(void){
    seed ^= seed<<13; seed ^= seed>>17; seed ^= seed<<5;
    return (seed>>8)*(1.f/16777216);
}
static float bell(float x){return expf(-x*x);}
static float mix(float a,float b,float f){return a+(b-a)*f;}
int main(int argc,char **argv){
    if(argc<4)return 1;
    for(char *s=argv[1];*s;s++)seed=(seed^(unsigned char)*s)*16777619u;
    int light=!strcmp(argv[2],"light");
    int black=!strcmp(argv[1],"vantablack"),white=!strcmp(argv[1],"white");
    int base=strtol(argv[3]+1,NULL,16);
    float phase=random01()*6.283185f, tilt=.42f+.55f*random01(), flip=random01();
    for(int j=0;j<=H/S;j++)for(int i=0;i<=W/S;i++){
        float x=(float)i*S/W,y=(float)j*S/H;
        if(flip>.5f)x=1-x;
        float u=x+tilt*y+.085f*sinf(5*y+phase)+.035f*sinf(6*x-3*y+phase);
        float v=.5f+.5f*cosf(6*x-3*y+phase);
        float glow=.55f*bell((u-.43f)*4)+.52f*bell((u-1.32f)*4.5f);
        float fold=.33f*bell((u-.32f)*18)+.24f*bell((u-1.22f)*12)
                 -.20f*bell((u-.23f)*9)-.18f*bell((u-1.1f)*11);
        float f=glow+fold+.23f*v-.12f;
        for(int k=0;k<3;k++){
            int shift=16-8*k;
            // Keep hue constant and vary only the illumination around the theme background.
            float b=(base>>shift)&255;
            float delta=(f-.24f)*(light?-24.f:26.f);
            float val=b+delta;
            if(black)val=3+30*f;
            if(white)val=251-24*f;
            grid[j][i][k]=val;
        }
    }
    printf("P6\n%d %d\n255\n",W,H);
    unsigned char row[W*3];
    for(int y=0;y<H;y++){
        int j=y/S;
        float dy=(y%S)/(float)S;
        for(int x=0;x<W;x++){
            int i=x/S;
            float dx=(x%S)/(float)S;
            float grain=(random01()+random01()+random01()-1.5f)*(black?3:5);
            for(int k=0;k<3;k++){
                float upper=mix(grid[j][i][k],grid[j][i+1][k],dx);
                float lower=mix(grid[j+1][i][k],grid[j+1][i+1][k],dx);
                float val=mix(upper,lower,dy)+grain+.5f;
                row[3*x+k]=val<0?0:val>255?255:(unsigned char)val;
            }
        }
        if(fwrite(row,1,sizeof row,stdout)!=sizeof row)return 1;
    }
    return 0;
}
