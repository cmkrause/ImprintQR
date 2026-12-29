export function sizing(version,border=4,width=null,height=null){
  const n=17+4*version+2*border;
  if(!Number.isInteger(version)||version<1||version>40||!Number.isInteger(border)||border<4||
     !Number.isSafeInteger(4*n)||(width===null&&height!==null)||
     [width,height].some(x=>x!==null&&(!Number.isSafeInteger(x)||x<1))) throw RangeError("Invalid dimensions");
  const pitch=width===null?null:Math.min(width,height??width)/n;
  return {modules:n,target:4*n,pitch,band:pitch===null?'unknown':pitch<3?'under3':pitch<4?'under4':'atTarget'};
}
