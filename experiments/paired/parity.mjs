import {generate} from "../../javascript/dist/index.js";
import {createInterface} from "node:readline";
for await (const line of createInterface({input:process.stdin})){
  const {id,...options}=JSON.parse(line);
  try{
    const result=await generate(options);
    console.log(JSON.stringify([id,result.version,result.errorCorrection,result.mask,Buffer.from(result.pixels).toString("base64")]));
  }catch(e){console.log(JSON.stringify([id,0,"",0,""]));}
}
