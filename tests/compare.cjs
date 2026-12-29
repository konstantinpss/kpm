const fs=require('fs'),vm=require('vm');
const box={TextDecoder,setTimeout,performance};
vm.createContext(box);
vm.runInContext(fs.readFileSync(__dirname+'/../web/analyzer.js','utf8'),box);
(async()=>{
 const {p,files}=JSON.parse(fs.readFileSync(0,'utf8')),results=[];
 for(const text of files){
  try{
   const r=await box.inspect(new Blob([text]).stream(),p,new AbortController().signal,()=>{});
   results.push([r.ok,r.top,r.end_z,r.bounds])
  }catch{results.push([false,null,null,null])}
 }
 console.log(JSON.stringify(results))
})()
