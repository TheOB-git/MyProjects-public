# Diagram Schema - codice html

> Bozza di lavoro di *Risonanze* di Oliviero Bagnoli, esportata da Google Drive il 24 dicembre 2026.
> Documento sorgente: `RISONANZE - Versioni`. Ultima modifica del documento sorgente: 7 ottobre 2026.
> Testo non revisionato per la pubblicazione; le versioni possono contraddirsi.

---

<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Resonances' time loop — fixed</title>

<script src="https://cdn.tailwindcss.com"></script>

<style>
body{
    background:#020617;
    margin:0;
    overflow:hidden;
    color:#e6eef8;
    font-family:Inter,system-ui;
}

.text-glow{
    filter:drop-shadow(0 0 8px rgba(0,0,0,.8));
}

.neon-blue{
    filter:drop-shadow(0 0 8px rgba(14,165,233,.8));
}

.neon-purple{
    filter:drop-shadow(0 0 8px rgba(168,85,247,.8));
}

.neon-red{
    filter:drop-shadow(0 0 8px rgba(239,68,68,.8));
}

.arrow-anim{
    stroke-dasharray:8 8;
    animation:dash 30s linear infinite;
}

.arrow-anim-fast{
    stroke-dasharray:8 8;
    animation:dash 15s linear infinite;
}

@keyframes dash{
    to{stroke-dashoffset:-400}
}

.label-text{
    paint-order:stroke;
    stroke:#020617;
    stroke-width:6;
    stroke-linejoin:round;
}

.label-box{
    fill:#020617;
    fill-opacity:.82;
    stroke:#1e293b;
    stroke-width:1;
}

.label-box-dark{
    fill:#020617;
    fill-opacity:.88;
    stroke:#334155;
    stroke-width:1;
}
</style>
</head>

<body class="w-screen h-screen flex items-center justify-center">

<svg id="svg" viewBox="0 0 1400 800"
     class="w-full h-full max-w-[1400px] max-h-[850px]">

<defs>
<linearGradient id="waveGrad" x1="0" x2="1">
<stop offset="0" stop-color="#38bdf8" stop-opacity="0"/>
<stop offset="0.15" stop-color="#38bdf8" stop-opacity="1"/>
<stop offset="0.85" stop-color="#38bdf8" stop-opacity="1"/>
<stop offset="1" stop-color="#38bdf8" stop-opacity="0"/>
</linearGradient>

<marker id="arrowRed"
        markerWidth="10"
        markerHeight="7"
        refX="8"
        refY="3.5"
        orient="auto">
<polygon points="0 0,10 3.5,0 7" fill="#ef4444"/>
</marker>

<marker id="arrowPurple"
        markerWidth="10"
        markerHeight="7"
        refX="8"
        refY="3.5"
        orient="auto">
<polygon points="0 0,10 3.5,0 7" fill="#a855f7"/>
</marker>
</defs>

<path id="wave"
      fill="none"
      stroke="url(#waveGrad)"
      stroke-width="4"
      class="neon-blue"/>

<g id="arrows"></g>
<g id="elements"></g>

</svg>

<script>

const startX = 100;
const endX = 1300;

const startYear = 1880;
const endYear = 2060;

const mapX = y =>
    startX + ((y-startYear)/(endYear-startYear))*(endX-startX);

const mapY = y =>
    400 - 200*Math.cos(2*Math.PI*(y-1980)/100);

let d = `M ${mapX(startYear)} ${mapY(startYear)}`;

for(let y=startYear+1;y<=endYear;y++){
    d += ` L ${mapX(y)} ${mapY(y)}`;
}

document
.querySelector('#wave')
.setAttribute('d',d);

const elements = document.getElementById('elements');
const arrows = document.getElementById('arrows');

const events = [

{
year:1900,
title:'1900',
desc:'Ettore [Grandpa] Born',
offsetY:-50,
anchor:'start'
},

{
year:1930,
title:'1930 - Nadir',
desc:'Ettore [Grandpa] creates time loop',
offsetY:80,
anchor:'middle'
},

{
year:1940,
title:'1940',
desc:'Paolo [Father] Born',
offsetY:35,
anchor:'left'
},

{
year:1965,
title:'1965',
desc:'Marco [Son] Born',
offsetY:40,
anchor:'left'
},

{
year:1970,
title:'1970',
desc:'Ettore dies',
offsetY:-60,
anchor:'left'
},

{
year:1980,
title:'1980 - Zenith',
desc:'Paolo [Father] absorbed by anomaly',
offsetY:-80,
anchor:'middle'
},

{
year:2010,
title:'2010',
desc:'Paolo dies of natural causes',
offsetY:60,
anchor:'left'
},

{
year:2030,
title:'2030 - Nadir',
desc:"Marco [Son]'s final choice",
offsetY:60,
anchor:'middle'
}

];

const placed=[];

events.forEach(ev=>{

    const x=mapX(ev.year);
    const y=mapY(ev.year);

    const node=document.createElementNS(
        'http://www.w3.org/2000/svg',
        'circle'
    );

    node.setAttribute('cx',x);
    node.setAttribute('cy',y);
    node.setAttribute('r',7);
    node.setAttribute('fill','#020617');
    node.setAttribute('stroke','#38bdf8');
    node.setAttribute('stroke-width',3);

    node.classList.add('neon-blue');

    elements.appendChild(node);

    let lx=x;
    let ly=y+ev.offsetY;

    for(const p of placed){

        if(
            Math.abs(lx-p.x)<80 &&
            Math.abs(ly-p.y)<30
        ){
            ly=p.y+(ly>p.y?40:-40);
        }
    }

    placed.push({x:lx,y:ly});

    const g=document.createElementNS(
        'http://www.w3.org/2000/svg',
        'g'
    );

    g.setAttribute(
        'transform',
        `translate(${lx},${ly})`
    );

    const t1=document.createElementNS(
        'http://www.w3.org/2000/svg',
        'text'
    );

    t1.setAttribute('x',0);
    t1.setAttribute('y',0);
    t1.setAttribute('text-anchor',ev.anchor);
    t1.setAttribute('fill','#f8fafc');
    t1.setAttribute('font-size',15);
    t1.setAttribute('font-weight','700');

    t1.setAttribute('class',
        'label-text text-glow'
    );

    t1.textContent=ev.title;

    const t2=document.createElementNS(
        'http://www.w3.org/2000/svg',
        'text'
    );

    t2.setAttribute('x',0);
    t2.setAttribute('y',24);
    t2.setAttribute('text-anchor',ev.anchor);
    t2.setAttribute('fill','#94a3b8');
    t2.setAttribute('font-size',11);

    t2.setAttribute('class',
        'label-text text-glow'
    );

    t2.textContent=ev.desc;

    g.appendChild(t1);
    g.appendChild(t2);

    elements.appendChild(g);

    requestAnimationFrame(()=>{

        const bbox=g.getBBox();

        const bg=document.createElementNS(
            'http://www.w3.org/2000/svg',
            'rect'
        );

        bg.setAttribute('x',bbox.x-10);
        bg.setAttribute('y',bbox.y-8);

        bg.setAttribute(
            'width',
            bbox.width+20
        );

        bg.setAttribute(
            'height',
            bbox.height+16
        );

        bg.setAttribute('rx',8);

        bg.setAttribute(
            'class',
            'label-box'
        );

        g.insertBefore(bg,t1);

    });

});

//
// Purple arrow
//

const p0={
    x:mapX(1980),
    y:mapY(1980)-15
};

const p1={
    x:mapX(1960),
    y:50
};

const p2={
    x:mapX(1940)+15,
    y:mapY(1940)-15
};

arrows.innerHTML += `
<path
d="M ${p0.x} ${p0.y}
Q ${p1.x} ${p1.y}
${p2.x} ${p2.y}"
fill="none"
stroke="#a855f7"
stroke-width="3"
class="neon-purple arrow-anim-fast"
marker-end="url(#arrowPurple)"
stroke-linecap="round"/>`;

const midX =
0.25*p0.x +
0.5*p1.x +
0.25*p2.x;

const midY =
0.25*p0.y +
0.5*p1.y +
0.25*p2.y;

arrows.innerHTML += `
<text
x="${midX}"
y="${midY+10}"
text-anchor="middle"
fill="#d8b4fe"
font-size="14"
font-weight="700"
class="label-text text-glow">
Paolo [Father] is reborn
</text>`;

//
// Red loop arrow
//

const r0={
    x:mapX(2040),
    y:mapY(2040)
};

const rc={
    x:mapX(1985),
    y:780
};

const r1={
    x:mapX(1930)+20,
    y:mapY(1930)+15
};

arrows.innerHTML += `
<path
d="M ${r0.x} ${r0.y}
Q ${rc.x} ${rc.y}
${r1.x} ${r1.y}"
fill="none"
stroke="#ef4444"
stroke-width="3"
class="neon-red arrow-anim"
marker-end="url(#arrowRed)"
stroke-linecap="round"/>`;

arrows.innerHTML += `
<text
x="${rc.x}"
y="710"
text-anchor="middle"
fill="#fca5a5"
font-size="14"
font-weight="700"
class="label-text text-glow">
Loop collapses &amp; resets
</text>`;

</script>

</body>
</html>
