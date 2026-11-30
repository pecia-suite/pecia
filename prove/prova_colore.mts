// Prova di app/src/lib/colore.ts (lanciata da prova_colore.py con i dati veri di LittleCMS).
import { readFileSync } from 'node:fs';
import { aCmyk, daCmyk, deltaE, aLab, daLab, aHsb, daHsb, limitaInchiostro, ritocca, type RGB } from '../app/src/lib/colore.ts';

const dati = JSON.parse(readFileSync(process.argv[2], 'utf8'));
let errori = 0;
const no = (m: string) => { console.log('  NO  ' + m); errori++; };
for (const [profilo, { lut, veri }] of Object.entries<any>(dati)) {
  let peggio = 0, scartoMax = 0;
  for (const v of veri) {
    const c = aCmyk(lut, v.rgb);
    peggio = Math.max(peggio, ...c.map((x, i) => Math.abs(x - v.cmyk[i])));
    scartoMax = Math.max(scartoMax, deltaE(daCmyk(lut, v.cmyk), v.ritorno));
  }
  if (peggio > 2.5) no(`${profilo}: CMYK lontano da LittleCMS (${peggio.toFixed(1)} punti)`);
  else if (scartoMax > 2) no(`${profilo}: colore stampato lontano da LittleCMS (ΔE ${scartoMax.toFixed(1)})`);
  else console.log(`  ok  ${profilo}: CMYK entro ${peggio.toFixed(1)} punti, colore entro ΔE ${scartoMax.toFixed(1)}`);
}
const x: RGB = [176, 36, 42];
const giro = (a: number[]) => a.every((v, i) => Math.abs(v - x[i]) < 1);
giro(daLab(...aLab(x))[0]) && giro(daHsb(...aHsb(x))) ? console.log('  ok  Lab e HSB andata e ritorno') : no('Lab o HSB');
const l = limitaInchiostro([80, 70, 60, 90], 240);
Math.abs(l.reduce((a, b) => a + b) - 240) < 0.01 && l[3] === 90 ? console.log('  ok  inchiostro limitato, il nero resta') : no('limite inchiostro');
// ritocco: un fondo blu, un bordo sfumato (tre quarti di fondo e un quarto di bianco) e il bianco di un testo;
// il fondo diventa rosso, il bordo si sposta un po' verso il rosso, il bianco resta
const px = (r: number, g: number, b: number) => [r, g, b, 255];
const s = { data: new Uint8ClampedArray([...px(30, 40, 200), ...px(86, 94, 214), ...px(255, 255, 255)]) } as unknown as ImageData;
const d = { data: new Uint8ClampedArray(12) } as unknown as ImageData;
ritocca(s, d, [30, 40, 200], [200, 30, 30]);
const ok = d.data[0] === 200 && d.data[2] === 30 && d.data[8] === 255 && d.data[4] > 86 && d.data[4] < 200;
ok ? console.log('  ok  ritocco istantaneo: fondo cambiato, bordo a metà, bianco fermo') : no('ritocco: ' + Array.from(d.data).join(','));
process.exit(errori ? 1 : 0);
