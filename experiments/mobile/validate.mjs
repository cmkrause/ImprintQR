import jsQR from 'jsqr';
import {createInterface} from 'node:readline';
for await(const line of createInterface({input:process.stdin})){
 const [n,img,data]=JSON.parse(line);
 const binary=new Uint8ClampedArray(Buffer.from(img,'base64'));
 console.log(Number(jsQR(binary,n,n,{inversionAttempts:"dontInvert"})?.data===data));
}
