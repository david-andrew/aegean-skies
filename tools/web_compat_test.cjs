const assert = require('node:assert/strict');
const {specializeUniforms,chooseTier,QUALITY_MODES,QUALITY_MAX_PIXELS,cappedSize}=require('../src/web_compat.js');
const {audit}=require('./check_web_shaders.cjs');
const source=`#version 300 es
precision highp float;
precision highp int;
struct S_Params { vec4 tint_; vec4[240] bones_; };
uniform S_Params u;
out vec4 frag_color;
vec4 f_tint_1(vec4 p, S_Params l_u_1) { return p*l_u_1.tint_; }
vec4 f_main_2(S_Params l_u_2) { return f_tint_1(vec4(1.0), l_u_2); }
void main() { frag_color=f_main_2(u); }
`;
const s=specializeUniforms(source);
assert.equal(audit(source,true).errors.length,1);
assert.equal(audit(source).uniforms,1);
assert.equal(audit(source).errors.length,0);
assert.match(s,/f_tint_1\(vec4\(1.0\)\)/);
assert.match(s,/f_main_2\(\)/);
assert.doesNotMatch(s,/uniform.*bones/);
assert.equal(specializeUniforms(s),s);
const two=source.replace('f_main_2(S_Params l_u_2)', 'f_main_2(S_Params l_u_2, S_Params l_u_3)').replace('f_main_2(u);', 'f_main_2(u, u);');
assert.match(specializeUniforms(two),/frag_color=f_main_2\(\)/);
assert.throws(()=>specializeUniforms(source.replace('return p*l_u_1.tint_;','l_u_1.tint_ = p; return p;')),/Mutable/);
assert.throws(()=>specializeUniforms(source.replace('f_main_2(u);','f_main_2(other);')),/Non-global/);
// Modern phones auto-select the phone full-look tier (mode 3: full tier-2 content, 850k px cap,
// quarter-res clouds). Older mobile GPUs and stepped-down phones stay on low (0).
assert.equal(chooseTier({mobile:true,renderer:'ANGLE (Qualcomm, Adreno (TM) 650, OpenGL ES 3.2)',textureLimit:4096,fragmentLimit:256}),3);
assert.equal(QUALITY_MODES[3],'phone');
assert.equal(QUALITY_MAX_PIXELS[3],850000);
assert.equal(chooseTier({mobile:true,renderer:'ANGLE (Qualcomm, Adreno (TM) 506, OpenGL ES 3.2)',textureLimit:4096,fragmentLimit:256}),0);
assert.equal(chooseTier({mobile:true,renderer:'Mali-G52',fragmentLimit:256}),0);
assert.equal(chooseTier({mobile:true,renderer:'ANGLE (Qualcomm, Adreno (TM) 650, OpenGL ES 3.2)',fragmentLimit:256,stepDown:true}),0);
// Explicit overrides work on phones and desktop, reaching every tier/mode.
assert.equal(chooseTier({mobile:true,override:'low'}),0);
assert.equal(chooseTier({mobile:true,override:'medium'}),1);
assert.equal(chooseTier({mobile:true,override:'high'}),2);
assert.equal(chooseTier({mobile:true,override:'phone'}),3);
assert.equal(chooseTier({renderer:'NVIDIA',override:'phone'}),3);
// Desktop and laptop paths stay unchanged (never pick the phone tier).
assert.equal(chooseTier({renderer:'NVIDIA',textureLimit:4096,fragmentLimit:1024}),0);
assert.equal(chooseTier({renderer:'Intel UHD 620'}),1);
assert.equal(chooseTier({renderer:'NVIDIA',fragmentLimit:224}),0);
assert.equal(chooseTier({renderer:'NVIDIA',fragmentLimit:1024,textureLimit:8192}),2);
assert.deepEqual(QUALITY_MAX_PIXELS,[230400,518400,2600000,850000]);
console.log('Web uniform specialization and quality selection passed');

// Changing the engine's rounded internal scale must not jitter a capped target.
const cap=cappedSize(2532,1170,844,390,230400);
assert.deepEqual(cap,[706,326]);
assert.deepEqual(cappedSize(1266,585,844,390,230400),cap);
assert.deepEqual(cappedSize(844,390,844,390,230400),cap);
assert.deepEqual(cappedSize(600,277,844,390,230400),[600,277]);
assert.deepEqual(cappedSize(1170,2532,390,844,230400),[326,706]);

// New compiler output may put the array size on its type rather than its name.
// Both forms must count all rows, including a shader that exceeds mobile limits.
for (const declaration of ['vec4[32] clouds', 'vec4 clouds[32]']) {
  const glsl=`#version 300 es\nprecision highp float;\nprecision highp int;\nuniform ${declaration};\nout vec4 color;\nvoid main(){color=clouds[0];}`;
  assert.equal(audit(glsl).uniforms,32);
  assert.equal(audit(glsl.replace(/32/g,'240')).errors.length,1);
}

// Scene resolution still follows the old cap/adaptive scale, while the HUD
// follows device pixels independently. Cover rotation, small windows and DPR.
const {resolutionPlan}=require('../src/web_compat.js');
for (const [cw,ch,dpr] of [[844,390,3],[390,844,3],[1280,720,1],[1920,1080,2],[320,240,1]]) {
  for (const mobile of [false,true]) for (const budget of [230400,518400,2600000]) {
    let previous;
    for (const adaptive of [1,.85,.72,.61,.52,.44]) {
      const top=Math.min(dpr,Math.sqrt(2600000/(cw*ch)));
      const d=Math.max(Math.min(top,1),top*adaptive);
      const w=Math.round(cw*d),h=Math.round(ch*d);
      const p=resolutionPlan(w,h,cw,ch,dpr,budget,mobile);
      const old=cappedSize(w,h,cw,ch,budget);
      assert(p.scene[0]<=old[0] && p.scene[1]<=old[1]);
      assert(old[0]-p.scene[0]<=1 && old[1]-p.scene[1]<=1);
      if(mobile) assert(p.display[0]*p.display[1]<=Math.max(1300000,budget));
      else assert.deepEqual(p.display,[cw*dpr,ch*dpr]);
      if (previous) assert.deepEqual(p.display,previous);
      previous=p.display;
      assert(p.scale>0 && p.scale<=1);
    }
  }
}
const phone=resolutionPlan(2372,1096,844,390,3,230400,true);
assert.deepEqual(phone.scene,[706,326]);
assert.deepEqual(phone.display,[1677,775]);
console.log('Independent scene/HUD budgets passed');

assert.equal(resolutionPlan(1280,720,1280,720,1,2600000,false).scale,1);

// Explicit High on a phone must retain its previous scene budget too.
const highPhone=resolutionPlan(2372,1096,844,390,3,2600000,true);
assert.deepEqual(highPhone.scene,[2372,1096]);

// A desktop HUD follows real device pixels even above the scene's 2.6 MP cap.
const desktop4k=resolutionPlan(2149,1209,1920,1080,2,518400,false);
assert.deepEqual(desktop4k.display,[3840,2160]);
assert.deepEqual(desktop4k.scene,[960,540]);

// One touch entirely between game updates.
const {watchQuickTaps} = require('../src/web_compat.js');
const on = {};
const sample = watchQuickTaps({addEventListener(name, f) { on[name] = f; }});
function finger(type, timeStamp, x = 15, count = 1) {
  const t = {identifier: 5, clientX: x, clientY: 40};
  on[type]({target:{tagName:'CANVAS'}, touches:Array(count).fill(t), changedTouches:[t], timeStamp});
}
const down = () => finger('touchstart', 0);
const up = (time = 1, x = 15) => finger('touchend', time, x, 0);
down(); up(); assert.equal(sample(), 1); assert.equal(sample(), 0);
down(); assert.equal(sample(), 0); up(); assert.equal(sample(), 0);
down(); finger('touchmove', 1, 55); up(2); assert.equal(sample(), 0);
down(); up(2, 44); assert.equal(sample(), 0);
down(); up(310); assert.equal(sample(), 0);
down(); finger('touchstart', 1, 16, 2); up(2); assert.equal(sample(), 0);
down(); on.touchcancel(); up(); assert.equal(sample(), 0);
down(); up(); on.blur(); assert.equal(sample(), 0);
