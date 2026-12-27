async function probe(c, versions) {
  const {data:url,background:mode,imprint:text,colors}=c;
  const lines=text.map((text,i)=>({text,color:colors[i]}));
  const font=await engine.loadTiny5();
  const overlay=engine.makeOverlay(text.map(t=>engine.textBitmap(t,font)), lines, mode);
  const rows=[];
  for(const version of versions) for(let mask=0;mask<8;mask++){
    const qr=QRCode.create(url,{version,errorCorrectionLevel:'H',maskPattern:mask});
    const n=qr.modules.size;
    const pixels=engine.overlayMatrix(qr,overlay);
    const pass=[4,16].map(scale=>{
      const img=engine.decoderImage(pixels,n,scale);
      return jsQR(img.data,img.width,img.height,{inversionAttempts:'dontInvert'})?.data===url;
    });
    rows.push({overlay:Array.from(overlay.whiteArea),ink:Array.from(overlay.foreground),version,mask,raw:Array.from(qr.modules.data),pixels:Array.from(pixels),pass});
  }
  return rows;
}

async function benchmark(c, profiles, rank) {
  const {data:url,background:mode,imprint:text,colors}=c;
  const lines=text.map((text,i)=>({text,color:colors[i]}));
  const start=performance.now();
  const first=await engine.generate({data:url,imprint:text,colors,background:mode,encoding:"auto",profile:"fast"});
  const fast=performance.now()-start; let chosen=first.pixels;
  let best=first.mask, score=-1;
  if(rank){
    const font=await engine.loadTiny5();
    const overlay=engine.makeOverlay(text.map(t=>engine.textBitmap(t,font)),lines,mode);
    for(let mask=first.mask;mask<8;mask++){
      const qr=QRCode.create(url,{version:first.version,errorCorrectionLevel:first.errorCorrection,maskPattern:mask});
      const pixels=engine.overlayMatrix(qr,overlay);
      const clean=engine.decoderImage(pixels,first.moduleCount);
      if(jsQR(clean.data,clean.width,clean.height,{inversionAttempts:'dontInvert'})?.data!==url) continue;
      const src=document.createElement('canvas');
      engine.drawResult(src,{pixels,moduleCount:first.moduleCount},16);
      let sum=0;
      profiles.forEach(([scale,blur,angle],i)=>{
        const side=(first.moduleCount+8)*scale;
        const ctx=new OffscreenCanvas(side,side).getContext('2d',{willReadFrequently:true});
        ctx.fillStyle='white';
        ctx.fillRect(0,0,side,side);
        ctx.translate(side/2,side/2);
        ctx.rotate(-angle*Math.PI/180);
        ctx.imageSmoothingQuality='high';
        ctx.filter='blur('+blur+'px)';
        ctx.drawImage(src,-side/2,-side/2,side,side);
        const image=ctx.getImageData(0,0,side,side);
        if(jsQR(image.data,side,side,{inversionAttempts:'dontInvert'})?.data===url) sum+=i+1;
      });
      if(sum>score){score=sum;best=mask;chosen=pixels;}
    }
  }
  return [performance.now()-start,best,score,fast,first.version,first.errorCorrection,first.mask,Array.from(first.pixels),Array.from(chosen)];
}
