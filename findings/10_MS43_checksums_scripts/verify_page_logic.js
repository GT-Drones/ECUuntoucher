const fs=require("fs");
const bins=fs.readdirSync("/mnt/user-data/uploads").filter(f=>/Siemens_MS43_MS430069.*\.bin$/.test(f)).map(f=>"/mnt/user-data/uploads/"+f);
// --- ported verbatim from index.html ---
const CRC_TAB=(()=>{const t=new Uint16Array(256);for(let i=0;i<256;i++){let c=i;for(let k=0;k<8;k++)c=c&1?(c>>>1)^0xA001:c>>>1;t[i]=c;}return t;})();
const CS_MS43=[
 {name:"Boot",at:0x3C24,init:0x2D2D,fileRanges:true,mask:0x7FFFF},
 {name:"Program",at:0x6FDE0,init:0x3030,fileRanges:true,mask:0x7FFFF},
 {name:"Calibration",at:0x73FE0,init:0x3936,fileRanges:true,mask:0x7FFFF}];
function csEntry(d,at){const v=new DataView(d.buffer,d.byteOffset,d.byteLength);const cnt=v.getUint16(at+2,true),ranges=[];for(let i=0;i<cnt&&i<16;i++)ranges.push([v.getUint32(at+4+8*i,true),v.getUint32(at+8+8*i,true)]);return{stored:v.getUint16(at,true),ranges};}
function csRanges(d,blk){if(!blk.fileRanges)return blk.ranges;const m=blk.mask||0x7FFFF;return csEntry(d,blk.at).ranges.map(([a,b])=>[a&m,b&m]);}
function csLayoutOk(d,blk){if(blk.fileRanges){const r=csRanges(d,blk);return r.length>=1&&r.length<=16&&r.every(([a,b])=>a<=b&&b<d.length);}return false;}
function csCompute(d,blk){let c=blk.init;for(const[a,b]of csRanges(d,blk))for(let i=a;i<=b;i++)c=(c>>>8)^CRC_TAB[(c^d[i])&0xFF];return c&0xFFFF;}
// --- run ---
let allgood=true;
for(const p of bins){
  const d=new Uint8Array(fs.readFileSync(p));
  const res=CS_MS43.map(blk=>{const st=csEntry(d,blk.at).stored,ca=csCompute(d,blk),lo=csLayoutOk(d,blk);if(st!==ca||!lo)allgood=false;return `${blk.name}:${lo?"":"BADLAYOUT "}${st===ca?"OK":("MISMATCH "+st.toString(16)+"!="+ca.toString(16))}`;});
  console.log(p.split("/").pop().slice(0,30).padEnd(32), res.join(" | "));
}
console.log("\nALL 13 BINS, ALL 3 CRC16 REPRODUCED:",allgood);
