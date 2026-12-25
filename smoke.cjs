// Minimal DOM stub for exercising the generated script without a browser.
const assert=require('node:assert/strict'),fs=require('node:fs');
let buttons=[],selects=[],blob;
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.value=''}
 append(e){this.children.push(e);if(e.tag==='button')buttons.push(e);if(e.tag==='select')selects.push(e)}
 replaceChildren(){this.children=[];selects=[]}
 setAttribute(){}
 click(){}
}
const nodes={};
global.document={createElement:t=>new Element(t),querySelector:s=>nodes[s]??=new Element(s),querySelectorAll:()=>buttons};
global.localStorage={getItem:()=>null,setItem:()=>{}};
URL.createObjectURL=b=>{blob=b;return 'blob:test'};
eval(fs.readFileSync('example/index.html','utf8').split('<script>')[1].split('</script>')[0]);
buttons[1].onclick();
assert.equal(selects.length,3);
selects[0].value='Use current value';selects[0].onchange();
nodes['#save'].onclick();
blob.text().then(x=>{assert.equal(JSON.parse(x)[0].value,5200);console.log('Filter and export passed')})
