const path=require("path"),fs=require("fs");
const {createExtractorFromData}=require("node-unrar-js");
(async()=>{
for (const archive of ["IR-Motor-bmp","40_GT_with_Refrences"]){
 const folder=path.resolve(__dirname,"../datasets/BNUT",archive);
 const data=fs.readFileSync(folder+".rar");
 const ex=await createExtractorFromData({data:Uint8Array.from(data).buffer});
 let n=0;
 for (const {fileHeader,extraction} of ex.extract().files){
  if(fileHeader.flags.directory)continue;
  const out=path.resolve(folder,fileHeader.name);
  if(!out.startsWith(folder+path.sep))throw Error("Path error");
  fs.mkdirSync(path.dirname(out),{recursive:true});fs.writeFileSync(out,extraction);n++;
 }
 console.log(archive,n)
}
})()
