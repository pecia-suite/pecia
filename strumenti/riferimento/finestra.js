// Finestra delle opzioni, uguale per tutti gli strumenti (JavaScript for Automation, già incluso in macOS).
// Uso: osascript -l JavaScript finestra.js 'SPEC_JSON' 'scelte precedenti (chiave=valore separati da TAB)' [nome file] [--prova|--istantanea FILE.png [--debug]]
//
// SPEC_JSON semplice (gli altri strumenti):
//   {"titolo": "...", "testo": "...", "bottone": "...",
//    "righe": [{"etichetta": "...", "tipo": "popup"|"campo"|"font", "chiave": "...",
//               "voci": [["valore", "etichetta"], ...], "suggerimento": "...", "predefinito": "..."}]}
// SPEC_JSON a schede (Crea copertina): al posto di "righe", "schede": [{"titolo": "Testi", "righe": [...]}].
// Stesso stile per tutti: finestra propria (titolo, testo, «nome file», righe, Annulla / bottone), una colonna,
// etichette a destra, spazi regolari; l'altezza segue la scheda visibile e le righe mostrate. Tipi:
//   "sezione"      titolo di gruppo con un filetto sotto
//   "info"         testo da leggere, in grigio ("altezza": righe)
//   "testo_lungo"  campo su più righe ("altezza": righe); gli a capo tornano come \n
//   "font"         tendina dei caratteri: in cima i «consigliati» installati ("consigliati": [["Sezione", [famiglie]]])
//   "peso"         gli stili installati della famiglia scelta nella riga "di" (Light, Book, Medium Italic…)
//   "colore"       tendina con un quadratino che mostra il colore ("colori": {"valore": "#RRGGBB"}, "chiave_hex")
//   "immagine"     anteprima del file ("percorso") e tendina del ruolo; con "slot": true è un posto vuoto che
//                  si riempie con il pulsante «Aggiungi immagine…» (esce anche "extraN=percorso", "N" da "slot_n")
//   "pulsante"     il pulsante «Aggiungi immagine…» (apre il selettore dei file del Mac)
//   "spunte"       caselle da spuntare su tre colonne ("voci"); il valore è l'elenco delle chiavi spuntate, a virgole
// Ogni riga può avere "aiuto" (una riga grigia sotto il controllo) e "mostra_se": {"chiave": "layout",
// "valori": [...]} (o "non": [...]): si vede solo quando serve, e le righe sotto salgono.
// Stampa le scelte come chiave=valore separati da TAB, oppure ANNULLA.
// «--prova» costruisce la finestra senza mostrarla e stampa le scelte predefinite (lo usa installa.sh);
// «--istantanea FILE.png» fa lo stesso e salva un PDF di ogni scheda (FILE_1.pdf…), per controllarla.
ObjC.import('Cocoa');

var DEBUG = false;
function dbg(m) { if (DEBUG) console.log(m); }

// famiglie di caratteri installate, in ordine alfabetico, senza quelle nascoste di sistema (che iniziano col punto)
function famiglie() {
  var a = ObjC.deepUnwrap($.NSFontManager.sharedFontManager.availableFontFamilies) || [];
  a = a.filter(function (f) { return f && f.charAt(0) !== '.'; });
  a.sort(function (x, y) { return x.toLowerCase() < y.toLowerCase() ? -1 : 1; });
  return a;
}

// stili installati di una famiglia, dal più leggero al più nero (corsivi dopo)
function stili(fam) {
  var m = ObjC.deepUnwrap($.NSFontManager.sharedFontManager.availableMembersOfFontFamily(fam)) || [];
  var out = [];
  m.forEach(function (x) {   // [nome PostScript, stile, peso 0-15, tratti]
    out.push({ nome: String(x[1]), peso: x[2], it: (x[3] & 1) ? 1 : 0 });
  });
  out.sort(function (a, b) { return a.it - b.it || a.peso - b.peso; });
  var seen = {};
  return out.filter(function (s) { if (seen[s.nome]) return false; seen[s.nome] = 1; return true; })
            .map(function (s) { return s.nome; });
}

function hexColor(h) {
  var m = /^#?([0-9a-f]{6})$/i.exec(h || '');
  if (!m) return null;
  var v = parseInt(m[1], 16);
  return $.NSColor.colorWithSRGBRedGreenBlueAlpha(((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255, 1);
}

function righeAiuto(r) { return r.aiuto ? Math.ceil(String(r.aiuto).length / 66) : 0; }
function nomeFile(p) { var s = String(p).split('/'); return s[s.length - 1]; }
function corto(s, n) { s = String(s); return s.length <= n ? s : s.slice(0, n - 8) + '…' + s.slice(-7); }

var C = {};          // chiave -> {kind, ctl, values, row, extra}
var RIGHE = [];      // tutte le righe disposte, per mostrare/nascondere e ridisporre
var CTL = null;
var BOTTONE = null;  // riga del pulsante «Aggiungi immagine…»

function valore(key) {
  var c = C[key];
  if (!c) return '';
  if (c.kind === 'popup') {
    var i = c.ctl.indexOfSelectedItem;
    return (i >= 0 && c.values[i]) ? c.values[i][0] : '';
  }
  if (c.kind === 'text') return ObjC.unwrap(c.ctl.string) || '';
  if (c.kind === 'spunte') return c.boxes.filter(function (b) { return b.ctl.state == 1; })
                                         .map(function (b) { return b.key; }).join(',');
  return ObjC.unwrap(c.ctl.stringValue) || '';
}

function visibile(r) {
  if (r.slot && !r._path) return false;
  if (r.tipo === 'pulsante' && RIGHE.filter(function (R) { return R.r.slot && !R.r._path; }).length === 0) return false;
  var m = r.mostra_se;
  if (!m) return true;
  var v = valore(m.chiave);
  if (m.valori) return m.valori.indexOf(v) >= 0;
  if (m.non) return m.non.indexOf(v) < 0;
  return true;
}

function riempiPesi(c, fam, want) {
  var p = c.ctl;
  p.removeAllItems;
  var vals = [];
  if (c.row.auto) vals.push(['auto', c.row.auto]);
  var st = stili(fam);
  if (!st.length) st = ['Regular', 'Italic', 'Bold'];
  st.forEach(function (s) { vals.push([s, s]); });
  var sel = 0;
  vals.forEach(function (v, i) {
    p.addItemWithTitle(v[1]);
    if (v[0] === want) sel = i;
  });
  if (want && sel === 0 && vals[0][0] !== want) {     // stile non trovato: il più simile per nome
    vals.forEach(function (v, i) { if (!sel && v[0].toLowerCase().indexOf(String(want).toLowerCase()) >= 0) sel = i; });
  }
  p.selectItemAtIndex(sel);
  c.values = vals;
}

function aggiornaColore(c) {
  if (!c.extra) return;
  try {
    var hx = (c.row.colori || {})[valore(c.row.chiave)];
    if (c.row.chiave_hex && valore(c.row.chiave) === 'hex') hx = valore(c.row.chiave_hex);
    var col = hexColor(hx);
    c.extra.hidden = !col;
    if (col) c.extra.fillColor = col;
  } catch (e) {}
}

// dispone le righe visibili di ogni scheda dall'alto, senza buchi; ricorda quanto è alta ogni scheda
var USATA = {};      // scheda -> altezza occupata dalle righe visibili
function disponi() {
  var per = {};
  USATA = {};
  RIGHE.forEach(function (R) {
    var vis = visibile(R.r);
    R.lab.hidden = !vis;
    R.ctls.forEach(function (x) { x.hidden = !vis; });
    if (!vis) return;
    var k = R.tab + ':' + R.col;
    var y = per[k] || (R.first || 0);
    var vh = R.view.frame.size.height;
    R.place(vh - y - R.h);
    per[k] = y + R.h;
    USATA[R.tab] = Math.max(USATA[R.tab] || 0, per[k]);
  });
}

function cambia() {
  Object.keys(C).forEach(function (k) {
    var c = C[k];
    if (c.kind === 'popup' && c.row.tipo === 'peso') {
      var fam = valore(c.row.di);
      if (fam && fam !== c.fam) { c.fam = fam; riempiPesi(c, fam, valore(k)); }
    }
  });
  disponi();
  Object.keys(C).forEach(function (k) { if (C[k].row.tipo === 'colore') aggiornaColore(C[k]); });
  if (RIDIMENSIONA) { RIDIMENSIONA(true); disponi(); }
}
var RIDIMENSIONA = null;   // adatta l'altezza della finestra alla scheda visibile

function anteprima(iv, path) {
  try {
    var im = $.NSImage.alloc.initWithContentsOfFile($(String(path)));
    if (!im.isNil()) iv.image = im;
  } catch (e) {}
}

// «Aggiungi immagine…»: il selettore dei file del Mac; ogni file riempie un posto libero
function sfoglia() {
  try {
    var panel = $.NSOpenPanel.openPanel;
    panel.canChooseFiles = true;
    panel.canChooseDirectories = false;
    panel.allowsMultipleSelection = true;
    panel.message = $('Scegli una o più immagini da aggiungere alla copertina');
    panel.prompt = $('Aggiungi');
    panel.allowedFileTypes = $(['jpg', 'jpeg', 'png', 'tif', 'tiff', 'webp', 'heic', 'bmp']);
    if (Number(panel.runModal) !== 1) { cambia(); return; }      // 1 = OK
    var urls = ObjC.deepUnwrap(panel.URLs.valueForKey('path')) || [];
    var usati = {};
    RIGHE.forEach(function (R) { if (R.r.tipo === 'immagine' && (R.r._path || !R.r.slot)) usati[valore(R.r.chiave)] = 1; });
    urls.forEach(function (p) {
      var R = RIGHE.filter(function (R) { return R.r.slot && !R.r._path; })[0];
      if (!R) return;
      R.r._path = p;
      R.lab.stringValue = $(corto(nomeFile(p), 26));
      anteprima(R.iv, p);
      var c = C[R.r.chiave];
      var pref = ['quarta', 'copertina', 'autore', 'seconda', 'logo'];
      var ruolo = pref.filter(function (x) { return !usati[x]; })[0] || 'no';
      usati[ruolo] = 1;
      c.values.forEach(function (v, i) { if (v[0] === ruolo) c.ctl.selectItemAtIndex(i); });
    });
  } catch (e) { dbg('sfoglia: ' + e); }
  cambia();
}

function run(argv) {
  var spec = JSON.parse(argv[0]);
  var prev = {};
  if (argv.length > 1 && argv[1]) {
    argv[1].split('\t').forEach(function (kv) {
      var i = kv.indexOf('=');
      if (i > 0) prev[kv.slice(0, i)] = kv.slice(i + 1);
    });
  }
  var nome = argv.length > 2 ? argv[2] : '';
  var prova = argv.length > 3 && (argv[3] === '--prova' || argv[3] === '--istantanea');
  var foto = argv.length > 4 && argv[3] === '--istantanea' ? argv[4] : '';
  DEBUG = argv.length > 5 && argv[5] === '--debug';
  dbg('inizio');

  var app = $.NSApplication.sharedApplication;
  app.setActivationPolicy($.NSApplicationActivationPolicyAccessory);
  try {
    ObjC.registerSubclass({ name: 'PulisciFinestra', methods: {
      'cambia:': { types: ['void', ['id']], implementation: function (sender) { cambia(); } },
      'sfoglia:': { types: ['void', ['id']], implementation: function (sender) { sfoglia(); } },
      'fine:': { types: ['void', ['id']], implementation: function (sender) {
        $.NSApplication.sharedApplication.stopModalWithCode(Number(sender.tag) === 1 ? 1000 : 1001); } },
      'windowWillClose:': { types: ['void', ['id']], implementation: function (n) {
        $.NSApplication.sharedApplication.stopModalWithCode(1001); } },
      'tabView:didSelectTabViewItem:': { types: ['void', ['id', 'id']], implementation: function (tv, it) {
        if (RIDIMENSIONA) { disponi(); RIDIMENSIONA(true); disponi(); } } } } });
    CTL = $.PulisciFinestra.alloc.init;
  } catch (e) { CTL = null; }

  var schede = spec.schede || [{ titolo: '', righe: spec.righe }];
  var tabbed = !!spec.schede;
  var ARIOSA = true;                       // stesso stile per tutti gli strumenti
  // misure: una colonna, etichette a destra, righe da 36 pt
  var PAD = 22, LAB = 196, GAPL = 14, CTRL = 380, ROW = 36, GAP = 0;
  var CW = PAD + LAB + GAPL + CTRL + PAD;

  function alto(r) {
    var h;
    if (r.tipo === 'sezione') h = 34;
    else if (r.tipo === 'info') h = Math.max(r.altezza || 1, Math.ceil(String(r.etichetta || '').length / 64)) * 15 + 10;
    else if (r.tipo === 'testo_lungo') h = (r.altezza || 3) * 18 + 16;
    else if (r.tipo === 'immagine') h = 44;
    else if (r.tipo === 'spunte') h = Math.ceil((r.voci || []).length / 3) * 24 + 12;
    else h = ROW;
    return h + righeAiuto(r) * 14 + (r.aiuto ? 2 : 0);
  }
  var layout = schede.map(function (s) {
    var h = 0;
    s.righe.forEach(function (r) { h += alto(r); });
    return { cols: [s.righe], h: h };
  });
  var H = 0;
  layout.forEach(function (L) { if (L.h > H) H = L.h; });
  var W = CW;
  H += 34;

  var tabv = null, corpo = null;
  if (tabbed) {
    tabv = $.NSTabView.alloc.initWithFrame($.NSMakeRect(0, 0, W + 16, H + 44));
    corpo = tabv;
  }
  var small = $.NSFont.systemFontOfSize(11);
  var grigio = $.NSColor.secondaryLabelColor;

  schede.forEach(function (s, ti) {
    var view = $.NSView.alloc.initWithFrame($.NSMakeRect(0, 0, W, H));
    view.autoresizesSubviews = true;
    if (tabbed) {
      var item = $.NSTabViewItem.alloc.initWithIdentifier($(String(ti)));
      item.label = s.titolo;
      item.view = view;
      tabv.addTabViewItem(item);
    } else {
      view.autoresizingMask = 2 | 16;          // si allarga con la finestra
      corpo = view;
    }
    layout[ti].cols.forEach(function (col, ci) {
      col.forEach(function (r, ri) {
        dbg('riga ' + r.chiave + ' ' + r.tipo);
        var ox = ci * (CW + GAP) + PAD;
        var cx = ox + LAB + GAPL;                 // dove cominciano i controlli
        var h = alto(r);
        var lab = $.NSTextField.labelWithString(r.tipo === 'info' || r.tipo === 'sezione' || r.tipo === 'pulsante'
                                                ? '' : (r.etichetta + (ARIOSA ? '' : ':')));
        try { lab.alignment = 2; } catch (e) {}          // 2 = a destra (la costante di JXA è quella vecchia)
        if (ARIOSA) try { lab.textColor = $.NSColor.labelColor; } catch (e) {}
        view.addSubview(lab);
        var want = (r.chiave in prev) ? prev[r.chiave] : (r.predefinito || '');
        var R = { r: r, tab: ti, col: ci, h: h, view: view, lab: lab, ctls: [], first: 16 };
        var ah = ARIOSA && r.aiuto ? righeAiuto(r) * 14 + 2 : 0;
        var ch = h - ah;                           // altezza del controllo, senza le righe d'aiuto
        var aiuto = null;
        if (r.aiuto && ARIOSA) {
          aiuto = $.NSTextField.wrappingLabelWithString(r.aiuto);
          aiuto.font = small; aiuto.textColor = grigio;
          view.addSubview(aiuto);
          R.ctls.push(aiuto);
        }
        // posizione dell'etichetta e dell'aiuto, in comune a tutti i tipi
        var mettiLab = function (top) {
          lab.frame = $.NSMakeRect(ox, top + h - ch + (ch - 22) / 2 + (r.tipo === 'testo_lungo' ? (ch - 22) / 2 - 6 : 0),
                                   LAB - (r.tipo === 'immagine' ? 46 : 0), 18);
          if (aiuto) aiuto.frame = $.NSMakeRect(cx + 2, top + 1, CTRL - 4, ah);
        };
        if (r.tipo === 'sezione') {
          var t = $.NSTextField.labelWithString(r.etichetta);
          t.font = $.NSFont.boldSystemFontOfSize(13);
          var line = $.NSBox.alloc.initWithFrame($.NSMakeRect(0, 0, 10, 1));
          line.boxType = 2;                         // NSBoxSeparator
          view.addSubview(t); view.addSubview(line);
          R.ctls.push(t, line);
          R.place = function (top) {
            t.frame = $.NSMakeRect(ox, top + 10, CW - 2 * PAD, 18);
            line.frame = $.NSMakeRect(ox, top + 6, CW - 2 * PAD, 1);
          };
        } else if (r.tipo === 'popup' || r.tipo === 'colore' || r.tipo === 'peso' || r.tipo === 'immagine') {
          var p = $.NSPopUpButton.alloc.initWithFramePullsDown($.NSMakeRect(0, 0, 10, 26), false);
          var sw = null, iv = null;
          var c = { kind: 'popup', ctl: p, values: r.voci || [], row: r };
          if (r.tipo === 'peso') {
            c.fam = valore(r.di) || '';
            riempiPesi(c, c.fam, want);
          } else {
            var sel = 0;
            r.voci.forEach(function (it, i) { p.addItemWithTitle(it[1]); if (want === it[0]) sel = i; });
            p.selectItemAtIndex(sel);
          }
          if (r.tipo === 'colore') {
            sw = $.NSBox.alloc.initWithFrame($.NSMakeRect(0, 0, 22, 22));
            sw.boxType = 4;                     // NSBoxCustom: riquadro pieno col colore scelto
            sw.titlePosition = 0;
            sw.cornerRadius = 5;
            sw.borderWidth = 0.5;
            sw.borderColor = $.NSColor.grayColor;
            sw.fillColor = $.NSColor.whiteColor;
            view.addSubview(sw);
            c.extra = sw;
            R.ctls.push(sw);
          }
          if (r.tipo === 'immagine') {
            iv = $.NSImageView.alloc.initWithFrame($.NSMakeRect(0, 0, 36, 36));
            iv.imageScaling = 3;                // NSImageScaleProportionallyUpOrDown
            iv.imageFrameStyle = 0;
            if (r.percorso && !prova) anteprima(iv, r.percorso);
            view.addSubview(iv);
            R.iv = iv;
            R.ctls.push(iv);
            lab.stringValue = $(corto(r.etichetta || (r.percorso ? nomeFile(r.percorso) : ''), 26));
            try { lab.lineBreakMode = 4; } catch (e) {}
          }
          if (CTL) { p.target = CTL; p.action = 'cambia:'; }
          view.addSubview(p);
          R.ctls.push(p);
          R.place = function (top) {
            mettiLab(top);
            var y = top + h - ch + (ch - 26) / 2;
            var pw = sw ? CTRL - 32 : CTRL;
            p.frame = $.NSMakeRect(cx, y, pw, 26);
            if (sw) sw.frame = $.NSMakeRect(cx + pw + 8, y + 2, 22, 22);
            if (iv) iv.frame = $.NSMakeRect(ox + LAB - 38, top + h - ch + (ch - 36) / 2, 36, 36);
          };
          C[r.chiave] = c;
        } else if (r.tipo === 'font') {
          // tendina: prima i consigliati installati (per sezione), poi tutti i caratteri
          var fp = $.NSPopUpButton.alloc.initWithFramePullsDown($.NSMakeRect(0, 0, 10, 26), false);
          var fams = famiglie();
          var have = {}; fams.forEach(function (f) { have[f.toLowerCase()] = f; });
          var vals = [], fsel = -1;
          var menu = fp.menu;
          menu.autoenablesItems = false;
          var addHeader = function (t) {
            var it = $.NSMenuItem.alloc.initWithTitleActionKeyEquivalent(t, null, '');
            it.enabled = false;
            menu.addItem(it);
            vals.push(null);
          };
          var addFam = function (fam) {
            menu.addItem($.NSMenuItem.alloc.initWithTitleActionKeyEquivalent(fam, null, ''));
            vals.push([fam, fam]);
            if (fam === want && fsel < 0) fsel = vals.length - 1;
            if (!prova) {
              try {
                var item = menu.itemAtIndex(vals.length - 1);
                var fnt = $.NSFontManager.sharedFontManager.fontWithFamilyTraitsWeightSize(fam, 0, 5, 14);
                var ok = !fnt.isNil() && fnt.coveredCharacterSet.characterIsMember(65)
                                      && fnt.coveredCharacterSet.characterIsMember(97);
                if (ok) item.attributedTitle = $.NSAttributedString.alloc.initWithStringAttributes(fam,
                  $.NSDictionary.dictionaryWithObjectForKey(fnt, $.NSFontAttributeName));
              } catch (e) {}
            }
          };
          (r.consigliati || []).forEach(function (sec) {
            var inst = sec[1].filter(function (f) { return have[f.toLowerCase()]; });
            if (!inst.length) return;
            addHeader(sec[0]);
            inst.forEach(function (f) { addFam(have[f.toLowerCase()]); });
          });
          if (vals.length) { menu.addItem($.NSMenuItem.separatorItem); vals.push(null); addHeader('Tutti i caratteri'); }
          if (want && !have[want.toLowerCase()]) addFam(want);   // un nome scritto a mano resta scelto
          fams.forEach(function (f) { addFam(f); });
          if (fsel < 0) fsel = vals.findIndex(function (v) { return v; });
          fp.selectItemAtIndex(fsel);
          if (CTL) { fp.target = CTL; fp.action = 'cambia:'; }
          view.addSubview(fp);
          R.ctls.push(fp);
          R.place = function (top) {
            mettiLab(top);
            fp.frame = $.NSMakeRect(cx, top + h - ch + (ch - 26) / 2, ARIOSA ? CTRL : CW - LAB - 2, 26);
          };
          C[r.chiave] = { kind: 'popup', ctl: fp, values: vals, row: r };
        } else if (r.tipo === 'info') {
          var ti_ = $.NSTextField.wrappingLabelWithString(r.etichetta || '');
          try { ti_.font = small; ti_.textColor = grigio; } catch (e) {}
          view.addSubview(ti_);
          R.ctls.push(ti_);
          R.place = function (top) { ti_.frame = $.NSMakeRect(ARIOSA ? cx : ox + 8, top + 2, ARIOSA ? CTRL : CW - 12, h - 6); };
        } else if (r.tipo === 'pulsante') {
          var b = $.NSButton.buttonWithTitleTargetAction($(r.etichetta || 'Aggiungi immagine…'), CTL, 'sfoglia:');
          try { b.bezelStyle = 1; } catch (e) {}
          view.addSubview(b);
          R.ctls.push(b);
          BOTTONE = R;
          R.place = function (top) { mettiLab(top); b.frame = $.NSMakeRect(cx - 6, top + h - ch + (ch - 32) / 2, 200, 32); };
        } else if (r.tipo === 'spunte') {
          var sel_ = String(want || '').split(',');
          var boxes = [];
          (r.voci || []).forEach(function (v, i) {
            var cb = $.NSButton.checkboxWithTitleTargetAction($(v[1]), CTL, 'cambia:');
            cb.state = sel_.indexOf(v[0]) >= 0 ? 1 : 0;
            view.addSubview(cb);
            R.ctls.push(cb);
            boxes.push({ ctl: cb, key: v[0], i: i });
          });
          R.place = function (top) {
            lab.frame = $.NSMakeRect(ox, top + h - 24, LAB, 18);
            if (aiuto) aiuto.frame = $.NSMakeRect(cx + 2, top + 1, CTRL - 4, ah);
            boxes.forEach(function (b) {
              var col = b.i % 3, row = Math.floor(b.i / 3);
              b.ctl.frame = $.NSMakeRect(cx + col * (CTRL / 3), top + h - 26 - row * 24, CTRL / 3 - 4, 20);
            });
          };
          C[r.chiave] = { kind: 'spunte', boxes: boxes, row: r };
        } else if (r.tipo === 'testo_lungo') {
          var fwid = ARIOSA ? CTRL : CW - LAB - 2;
          var sv = $.NSScrollView.alloc.initWithFrame($.NSMakeRect(0, 0, fwid, ch - 8));
          sv.hasVerticalScroller = true;
          sv.borderType = $.NSBezelBorder;
          var tv = $.NSTextView.alloc.initWithFrame($.NSMakeRect(0, 0, fwid - 18, ch - 8));
          tv.minSize = $.NSMakeSize(0, ch - 8);
          tv.maxSize = $.NSMakeSize(10000, 100000);
          tv.verticallyResizable = true;
          tv.horizontallyResizable = false;
          tv.textContainer.widthTracksTextView = true;
          tv.textContainerInset = $.NSMakeSize(4, 4);
          tv.richText = false;
          try { tv.automaticQuoteSubstitutionEnabled = false; tv.font = $.NSFont.systemFontOfSize(12); } catch (e) {}
          tv.string = String(want).replace(/\\n/g, '\n');
          sv.documentView = tv;
          view.addSubview(sv);
          R.ctls.push(sv);
          R.place = function (top) {
            mettiLab(top);
            lab.frame = $.NSMakeRect(ox, top + h - 24, LAB, 18);
            sv.frame = $.NSMakeRect(cx, top + h - ch + 4, fwid, ch - 8);
          };
          C[r.chiave] = { kind: 'text', ctl: tv, row: r };
        } else {
          var fwid2 = ARIOSA ? CTRL : CW - LAB - 6;
          var f = $.NSTextField.alloc.initWithFrame($.NSMakeRect(0, 0, fwid2, 24));
          if (r.suggerimento) f.placeholderString = r.suggerimento;
          if (want) f.stringValue = want;
          if (r.chiave_colore_di && CTL) { f.target = CTL; f.action = 'cambia:'; }
          view.addSubview(f);
          R.ctls.push(f);
          R.place = function (top) {
            mettiLab(top);
            f.frame = $.NSMakeRect(ARIOSA ? cx : ox + LAB + 2, top + h - ch + (ch - 24) / 2, fwid2, 24);
          };
          C[r.chiave] = { kind: 'field', ctl: f, row: r };
        }
        [lab].concat(R.ctls).forEach(function (x) { try { x.autoresizingMask = 8; } catch (e) {} });  // restano in alto
        RIGHE.push(R);
      });
    });
  });
  dbg('righe fatte');

  // ---- la finestra: intestazione, schede (o righe), pulsanti; l'altezza segue la scheda visibile
  var esito = null;
  try {
  var M = 20;                                       // margine della finestra
  var WW = tabbed ? W + 16 + 2 * M : W - 2 * PAD + 2 * M;
  var titolo = $.NSTextField.labelWithString(spec.titolo || 'Opzioni');
  titolo.font = $.NSFont.boldSystemFontOfSize(15);
  var sotto = (spec.testo || '') + (nome ? (spec.testo ? '\n' : '') + '«' + nome + '»' : '');
  var sott = $.NSTextField.wrappingLabelWithString(sotto);
  sott.font = $.NSFont.systemFontOfSize(12);
  sott.textColor = grigio;
  sott.preferredMaxLayoutWidth = WW - 2 * M;
  var hs = sotto ? Math.ceil(sott.fittingSize.height) : 0;
  var HEAD = 14 + 20 + (hs ? 4 + hs : 0) + 12;    // sopra, titolo, testo, spazio sotto
  var FOOT = 60;                                    // pulsanti
  var CHROME = tabbed ? (H + 44) - tabv.contentRect.size.height : 0;   // linguette e bordi delle schede

  var bodyH = function (ti) { return Math.max(90, (USATA[ti] || 0) + 18) + CHROME; };
  var contentH = function (ti) { return HEAD + bodyH(ti) + FOOT; };

  var win = $.NSPanel.alloc.initWithContentRectStyleMaskBackingDefer(
    $.NSMakeRect(0, 0, WW, HEAD + H + 44 + FOOT), 1 | 2, $.NSBackingStoreBuffered, false);
  win.title = $(spec.titolo || 'Opzioni');
  try { win.titleVisibility = 1; } catch (e) {}     // il titolo è già dentro, in grassetto
  try { win.releasedWhenClosed = false; win.hidesOnDeactivate = false; } catch (e) {}
  var cv = win.contentView;
  cv.autoresizesSubviews = true;
  var CH0 = HEAD + H + 44 + FOOT;
  titolo.frame = $.NSMakeRect(M, CH0 - 14 - 20, WW - 2 * M, 20);
  titolo.autoresizingMask = 8;
  cv.addSubview(titolo);
  if (hs) {
    sott.frame = $.NSMakeRect(M, CH0 - 14 - 20 - 4 - hs, WW - 2 * M, hs);
    sott.autoresizingMask = 8;
    cv.addSubview(sott);
  }
  if (tabbed) {
    tabv.frame = $.NSMakeRect(M - 7, FOOT, WW - 2 * M + 14, CH0 - HEAD - FOOT);
  } else {
    corpo.frame = $.NSMakeRect(M - PAD, FOOT, W, CH0 - HEAD - FOOT);
    var filo = $.NSBox.alloc.initWithFrame($.NSMakeRect(M, CH0 - HEAD + 2, WW - 2 * M, 1));
    filo.boxType = 2;
    filo.autoresizingMask = 8;
    cv.addSubview(filo);
  }
  corpo.autoresizingMask = 2 | 16;
  cv.addSubview(corpo);
  var bOk = $.NSButton.buttonWithTitleTargetAction($(spec.bottone || 'OK'), CTL, 'fine:');
  var bNo = $.NSButton.buttonWithTitleTargetAction($('Annulla'), CTL, 'fine:');
  bOk.tag = 1; bNo.tag = 0;
  bOk.keyEquivalent = $('\r');
  bNo.keyEquivalent = $(String.fromCharCode(27));
  var wOk = Math.max(96, bOk.fittingSize.width + 16), wNo = Math.max(96, bNo.fittingSize.width + 16);
  bOk.frame = $.NSMakeRect(WW - M - wOk + 6, 14, wOk, 32);
  bNo.frame = $.NSMakeRect(WW - M - wOk - wNo + 6, 14, wNo, 32);
  [bOk, bNo].forEach(function (b) { b.autoresizingMask = 32; cv.addSubview(b); });
  if (CTL) { win.delegate = CTL; if (tabv) tabv.delegate = CTL; }

  RIDIMENSIONA = function (anim) {
    var ti = tabv ? tabv.indexOfTabViewItem(tabv.selectedTabViewItem) : 0;
    var want = win.frameRectForContentRect($.NSMakeRect(0, 0, WW, contentH(ti)));
    var f = win.frame;
    if (Math.abs(f.size.height - want.size.height) < 1) return;
    var top = f.origin.y + f.size.height;
    win.setFrameDisplayAnimate($.NSMakeRect(f.origin.x, top - want.size.height, want.size.width, want.size.height),
                               true, !!anim && win.isVisible);
  };
  cambia();
  RIDIMENSIONA(false);
  disponi();
  dbg('cambia fatto');

  if (foto) {                       // un PDF per scheda: FILE_1.pdf, FILE_2.pdf…
    try { win.appearance = $.NSAppearance.appearanceNamed('NSAppearanceNameAqua'); } catch (e) {}
    var n = tabbed ? tabv.numberOfTabViewItems : 1;
    for (var i = 0; i < n; i++) {
      if (tabbed) tabv.selectTabViewItemAtIndex(i);
      RIDIMENSIONA(false); disponi();
      cv.layoutSubtreeIfNeeded;
      win.display;
      dbg('foto ' + i);
      var pdf = cv.dataWithPDFInsideRect(cv.bounds);
      pdf.writeToFileAtomically($(foto.replace(/\.png$/, '') + '_' + (i + 1) + '.pdf'), true);
    }
    if (tabbed) { tabv.selectTabViewItemAtIndex(0); RIDIMENSIONA(false); disponi(); }
  }
  if (!prova) {
    try { win.level = 3; } catch (e) {}   // sopra le altre finestre (NSFloatingWindowLevel)
    win.center;
    try { app.activateIgnoringOtherApps(true); } catch (e) { try { app.activate; } catch (e2) {} }
    win.makeKeyAndOrderFront(null);
    var res = app.runModalForWindow(win);
    win.orderOut(null);
    if (Number(res) !== 1000) return 'ANNULLA';   // il ponte JXA a volte dà numeri come testo («1000»)
  }

  } catch (err) {
    // ripiego: se la finestra propria non si costruisce, il vecchio avviso di macOS con le stesse righe
    dbg('finestra propria non riuscita: ' + err);
    RIDIMENSIONA = null;
    var alert = $.NSAlert.alloc.init;
    alert.messageText = spec.titolo || 'Opzioni';
    alert.informativeText = (spec.testo || '') + (nome ? (spec.testo ? '\n' : '') + '«' + nome + '»' : '');
    alert.addButtonWithTitle(spec.bottone || 'OK');
    alert.addButtonWithTitle('Annulla');
    corpo.frame = $.NSMakeRect(0, 0, tabbed ? W + 16 : W, H + 44);
    alert.accessoryView = corpo;
    alert.layout;
    cambia();
    if (!prova) {
      try { alert.window.level = 3; } catch (e) {}
      try { app.activateIgnoringOtherApps(true); } catch (e) {}
      var r2 = alert.runModal;
      if (Number(r2) !== 1000) return 'ANNULLA';
    }
  }

  var out = [];
  Object.keys(C).forEach(function (key) {
    var c = C[key];
    if (c.row.slot && !c.row._path) return;
    out.push(key + '=' + String(valore(key)).replace(/\t/g, ' ').replace(/\r?\n/g, '\\n'));
    if (c.row.slot) out.push('extra' + c.row.slot_n + '=' + String(c.row._path).replace(/\t/g, ' '));
  });
  return out.join('\t');
}
