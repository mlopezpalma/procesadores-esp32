// Página de ajuste del robot de equilibrio (HTML y JavaScript). Se
// guarda en la flash y se sirve tal cual en «/». Abre un WebSocket
// en «/ws»: recibe «ms,th,thref,v,u,us» y manda órdenes como «kpa 80».
#pragma once
const char PAGINA[] = R"HTML(<!doctype html>
<html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<title>Equilibrio</title>
<style>body{font-family:sans-serif;margin:1em}
label{display:block;margin:.4em 0}input{width:60%}</style>
<h1>Robot de equilibrio</h1>
<canvas id="g" width="600" height="200"
 style="border:1px solid #888;width:100%"></canvas>
<p id="info">conectando…</p>
<div id="mandos"></div>
<script>
const P=[["kpa",0,200,80],["kda",0,30,10],["kpv",0,3,0.8],
 ["kiv",0,3,0.8],["v",-0.4,0.4,0],["w",-3,3,0],["tau",0.05,2,0.5]];
const ws=new WebSocket("ws://"+location.host+"/ws");
const datos=[];
for(const [n,a,b,v] of P){
 const l=document.createElement("label");
 l.innerHTML=n+' <input type=range min='+a+' max='+b+' step='+
  (b-a)/200+' value='+v+'> <span>'+v+'</span>';
 const i=l.querySelector("input"),s=l.querySelector("span");
 i.oninput=()=>{s.textContent=i.value;ws.send(n+" "+i.value)};
 document.getElementById("mandos").appendChild(l);}
ws.onmessage=e=>{const c=e.data.split(",").map(Number);
 datos.push(c);if(datos.length>250)datos.shift();
 document.getElementById("info").textContent="θ = "+c[1].toFixed(2)+
  "°  v = "+c[3].toFixed(2)+" m/s  u = "+c[4].toFixed(1)+" V  "+
  "cálculo "+c[5]+" µs";dibujar();};
function dibujar(){const g=document.getElementById("g"),
 x=g.getContext("2d");x.clearRect(0,0,600,200);
 for(const [k,col] of [[2,"#999"],[1,"#000"]]){x.strokeStyle=col;
  x.beginPath();datos.forEach((c,i)=>{const y=100-c[k]*10;
  i?x.lineTo(i*2.4,y):x.moveTo(0,y)});x.stroke();}}
</script></html>)HTML";
