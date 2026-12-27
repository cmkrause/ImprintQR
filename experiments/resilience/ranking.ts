// Pixels per module, Gaussian sigma in pixels, counterclockwise degrees.
export const profiles = [[5,.30,.25],[4,.45,-.40],[3,.60,.65],
  [2,.20,-.35],[2,.50,.70],[2,.70,-.80]] as const;

export function penalty(p: Uint8ClampedArray, n: number) {
  const bits = new Uint8Array(n*n);
  let count = 0, sum = 0;
  for (let i=0; i<bits.length; i++) {
    const k=4*i;
    bits[i]=Number(299*p[k]+587*p[k+1]+114*p[k+2]<128000);
    count+=bits[i];
    if (i>=n && i%n && bits[i]===bits[i-1] && bits[i]===bits[i-n] && bits[i]===bits[i-n-1]) sum+=3;
  }
  for (const step of [1,n]) for(let line=0; line<n; line++) {
    let run=0, last=-1, pattern=0;
    for(let j=0; j<n; j++) {
      const bit=bits[(step===1 ? line*n : line)+j*step];
      run=bit===last ? run+1 : 1;
      last=bit;
      if(run>=5) sum+=run===5 ? 3 : 1;
      pattern=((pattern<<1)|bit)&2047;
      if(j>=10 && (pattern===0b10111010000 || pattern===0b00001011101)) sum+=40;
    }
  }
  return sum+10*Math.floor(Math.abs(100*count/(n*n)-50)/5);
}

// Rotate a module-aligned raster and apply a separable Gaussian without DOM APIs.
export function sample(src: Uint8ClampedArray, side: number, sigma: number, degrees: number) {
  const a=degrees*Math.PI/180, cos=Math.cos(a), sin=Math.sin(a), mid=(side-1)/2;
  const rotated=new Uint8ClampedArray(src.length), tmp=new Uint8ClampedArray(src.length);
  const read=(x:number,y:number,c:number)=>x<0||y<0||x>=side||y>=side ? 255 : src[4*(y*side+x)+c];
  for(let y=0;y<side;y++) for(let x=0;x<side;x++){
    const u=mid+(x-mid)*cos-(y-mid)*sin, v=mid+(x-mid)*sin+(y-mid)*cos;
    const i=Math.floor(u), j=Math.floor(v), dx=u-i, dy=v-j;
    for(let c=0;c<3;c++) rotated[4*(y*side+x)+c]=
      (1-dy)*((1-dx)*read(i,j,c)+dx*read(i+1,j,c))+
      dy*((1-dx)*read(i,j+1,c)+dx*read(i+1,j+1,c));
  }
  const radius=Math.ceil(3*sigma);
  const weights=Array.from({length:2*radius+1},(_,i)=>Math.exp(-((i-radius)**2)/(2*sigma*sigma)));
  const norm=weights.reduce((x,y)=>x+y);
  for(const stride of [1,side]){
    const input=stride===1?rotated:tmp, output=stride===1?tmp:rotated;
    for(let i=0;i<side*side;i++){
      const coord=stride===1?i%side:Math.floor(i/side);
      for(let c=0;c<3;c++){
        let total=0;
        for(let d=-radius;d<=radius;d++)
          total+=weights[d+radius]*(coord+d<0||coord+d>=side?255:input[4*(i+d*stride)+c]);
        output[4*i+c]=total/norm;
      }
      output[4*i+3]=255;
    }
  }
  return rotated;
}

