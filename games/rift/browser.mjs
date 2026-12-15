// Asset-sharing control. This build reads the authored files, never starts Auteur.
import {readFileSync,writeFileSync} from "node:fs"
import {stripTypeScriptTypes} from "node:module"
import {join} from "node:path"
const [, , root, out] = process.argv
const read = file=>readFileSync(join(root,file))
const assets={}, textures={}, locations={}, scenery=[]
for (const line of read("scene.world").toString().split("\n")){
  const [key,...v]=line.split(" "), [id,kind]=key.split(".")
  if(kind==="position") locations[id]=v.map(Number)
  if(kind!=="model" || (id>=500 && id<700) || (id>=750 && id<820) || (id>=850 && id<867)) continue
  const path=v[0],name=path.slice(7,-5)
  if(!assets[name]) {
    const mesh=JSON.parse(read(path)),tex=mesh.images[0].uri
    textures[tex]??=read("models/"+tex).toString("base64")
    assets[name]=[mesh.buffers[0].uri.split(",")[1],tex]
  }
  if(id>=100) scenery.push([name,...locations[id]])
}
const physics=stripTypeScriptTypes(read("rules/main.ts").toString().split("function chase(")[0])
const template=readFileSync(new URL("./control.html",import.meta.url),"utf8")
writeFileSync(out,template.replace("/* FLIGHT */",()=>physics).replace("/* DATA */",()=>
  'const [assets,textures,scenery]='+JSON.stringify([assets,textures,scenery])))
