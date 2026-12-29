import type QRCodeTypes from "qrcode";

type Mode = 1 | 2 | 4;
type Path = [Mode, number][];
type State = {bits: number; mode: number; phase: number; path: Path};
const costs = {1:[4,3,3], 2:[6,5], 4:[8]};
function better(a: State, b: State) {
  if (a.bits !== b.bits) return a.bits < b.bits;
  if (a.path.length !== b.path.length) return a.path.length < b.path.length;
  for (let i=0; i<a.path.length; i++) {
    for (const j of [0,1]) {
      if (a.path[i][j] !== b.path[i][j]) return a.path[i][j] < b.path[i][j];
    }
  }
  return false;
}

// Future costs depend only on mode and phase within a numeric/alphanumeric group.
function optimal(data: string, version: number, modes: Mode[]): Path {
  const group = version < 10 ? 0 : version < 27 ? 1 : 2;
  const headers = {1: 14+2*group, 2: 13+2*group, 4: group ? 20 : 12};
  let states: State[] = [{bits:0,mode:0,phase:0,path:[]}];
  for (let end=1; end<=data.length; end++) {
    const next = new Map<number,State>();
    const ch = data[end-1];
    for (const mode of modes) {
      if (mode===1 && !/[0-9]/.test(ch)) continue;
      if (mode===2 && !"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:".includes(ch)) continue;
      for (const s of states) {
        const same = s.mode === mode;
        const index = same ? s.phase : 0;
        const phase = (index+1)%costs[mode].length;
        const bits = s.bits + costs[mode][index] + (same ? 0 : headers[mode]);
        const path: Path = [...(same ? s.path.slice(0,-1) : s.path),[mode,end]];
        const candidate = {bits,mode,phase,path};
        const key = 3*mode+phase;
        const old = next.get(key);
        if (!old || better(candidate,old)) next.set(key,candidate);
      }
    }
    states = [...next.values()];
  }
  return states.reduce((a,b)=>better(a,b)?a:b).path;
}

export function alternatives(data: string, version: number) {
  const n = data.length;
  const paths: Path[] = [optimal(data,version,[1,2,4]),optimal(data,version,[1,4])];
  for (const i of [1,2,3]) paths.push([[4,Math.floor(i*n/4)],[4,n]]);
  const seen = new Set([JSON.stringify([[4,n]])]);
  const streams: QRCodeTypes.QRCodeSegment[][] = [];
  for (const path of paths) {
    const key=JSON.stringify(path);
    if (!path[0][1] || seen.has(key)) continue;
    seen.add(key);
    streams.push(path.map(([mode,end],i): QRCodeTypes.QRCodeSegment=>{
      const text=data.slice(i ? path[i-1][1] : 0,end);
      return mode===4 ? {mode:"byte",data:new TextEncoder().encode(text)}
        : mode===1 ? {mode:"numeric",data:text} : {mode:"alphanumeric",data:text};
    }));
  }
  return streams;
}
