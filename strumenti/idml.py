"""Scrittura di file IDML minimi (una pagina) che Affinity apre con livelli, cornici di testo vere,
campioni di colore e stili di paragrafo e di carattere «basati su» uno stile base. Unità: millimetri in
ingresso, punti nel file.

Coordinate IDML: gli oggetti stanno nello spazio della doppia pagina, con l'origine al centro della pagina;
qui si lavora in mm dall'angolo in alto a sinistra della pagina (al vivo escluso) e si converte.

Stili: pstyle(nome, based='Base', **attributi). Uno stile scrive solo gli attributi che gli si danno: tutto il
resto lo eredita dallo stile su cui si basa (come in Affinity: si cambia il carattere della base e cambia tutto).
Attributi: font, style (nome esatto dello stile del carattere: Regular, Light, Medium Italic…), size, leading,
align, color, tracking, caps (True/'all', 'small', False), space_before, space_after, hyphenate, language
('it', 'en'…), kerning ('optical'|'metric'), keep_lines (righe minime in testa e in coda: vedove e orfane),
balance (righe bilanciate), ligatures, first_indent, left_indent."""
import base64, zipfile
from xml.sax.saxutils import escape

PT = 72 / 25.4
DOM = '15.0'
NS = 'xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging"'
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'

# Rotazione dei testi verticali. IDML ha l'asse y verso il basso: la matrice «0 1 -1 0» porta la riga di testo
# verso il basso (si legge dall'alto verso il basso) secondo la specifica Adobe. Il valore usato è quello
# verificato aprendo il file di prova in Affinity (vedi _sviluppo/prove_idml/): non cambiarlo senza riprovare.
ROT_GIU = '0 1 -1 0'      # dall'alto verso il basso
ROT_SU = '0 -1 1 0'       # dal basso verso l'alto
LINGUE = {'it': '$ID/Italian', 'en': '$ID/English: UK', 'en_us': '$ID/English: USA', 'es': '$ID/Spanish',
          'fr': '$ID/French', 'de': '$ID/German: 2006 Reform'}


def q(s):
    return escape(str(s), {'"': '&quot;'})


def f(v):
    return ('%.4f' % v).rstrip('0').rstrip('.')


def _sref(kind, name):
    """Riferimento a uno stile (i due punti e altri segni si codificano come fa InDesign)."""
    return '%s/%s' % (kind, q(name).replace(':', '%3a'))


class Doc:
    def __init__(self, width_mm, height_mm, bleed_mm=0, name='copertina'):
        self.w, self.h, self.bleed, self.name = width_mm * PT, height_mm * PT, bleed_mm * PT, name
        self.layers = []          # (id, nome)
        self.colors = {}          # nome -> (spazio, valori)
        self.pstyles = {}         # nome -> (basato su, attributi)
        self.cstyles = {}         # nome -> (basato su, attributi)
        self.items = []           # xml degli oggetti, in ordine dal basso verso l'alto
        self.stories = {}         # id -> xml
        self.guides = []          # (orientamento, posizione mm)
        self.n = 0

    # ---------------------------------------------------------------- risorse
    def uid(self, p='u'):
        self.n += 1
        return '%s%x' % (p, 0x100 + self.n)

    def layer(self, name, printable=True):
        lid = 'ly' + str(len(self.layers) + 1)
        self.layers.append((lid, name, printable))
        return lid

    def group_last(self, n, name):
        """Raggruppa gli ultimi n oggetti (es. le barre del codice) in un gruppo con nome."""
        items, self.items = self.items[-n:], self.items[:-n]
        layer = items[0].split('ItemLayer="', 1)[1].split('"', 1)[0]
        self.items.append('<Group Self="%s" ItemLayer="%s" Name="%s" Visible="true" Locked="false" '
                          'ItemTransform="1 0 0 1 0 0">%s</Group>' % (self.uid(), layer, q(name), ''.join(items)))

    def color(self, name, cmyk=None, rgb=None):
        if cmyk is not None:
            self.colors[name] = ('CMYK', ' '.join(f(v) for v in cmyk))
        else:
            self.colors[name] = ('RGB', ' '.join(f(v) for v in rgb))
        return 'Color/' + name

    def pstyle(self, name, based=None, **a):
        """Stile di paragrafo. based=None: si basa su «nessuno» e va dato completo (è la base)."""
        self.pstyles[name] = (based, a)
        return 'ParagraphStyle/' + name

    def cstyle(self, name, based=None, **a):
        self.cstyles[name] = (based, a)
        return 'CharacterStyle/' + name

    def guide(self, orient, pos_mm):
        self.guides.append((orient, pos_mm))

    # ---------------------------------------------------------------- geometria
    def _pt(self, x_mm, y_mm):
        return x_mm * PT - self.w / 2, y_mm * PT - self.h / 2

    @staticmethod
    def _geom(pts):
        a = ''.join('<PathPointType Anchor="{0} {1}" LeftDirection="{0} {1}" RightDirection="{0} {1}"/>'
                    .format(f(px), f(py)) for px, py in pts)
        return ('<Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>%s'
                '</PathPointArray></GeometryPathType></PathGeometry></Properties>' % a)

    def _path(self, x, y, w, h):
        x0, y0 = self._pt(x, y)
        x1, y1 = x0 + w * PT, y0 + h * PT
        return self._geom([(x0, y0), (x0, y1), (x1, y1), (x1, y0)])

    def _oval(self, x, y, w, h):
        """Ellisse inscritta nel riquadro: quattro punti con le maniglie delle curve di Bézier."""
        x0, y0 = self._pt(x, y)
        rx, ry = w * PT / 2, h * PT / 2
        cx, cy = x0 + rx, y0 + ry
        k = 0.5522847498
        pts = [((cx, cy - ry), (cx - rx * k, cy - ry), (cx + rx * k, cy - ry)),
               ((cx + rx, cy), (cx + rx, cy - ry * k), (cx + rx, cy + ry * k)),
               ((cx, cy + ry), (cx + rx * k, cy + ry), (cx - rx * k, cy + ry)),
               ((cx - rx, cy), (cx - rx, cy + ry * k), (cx - rx, cy - ry * k))]
        a = ''.join('<PathPointType Anchor="%s %s" LeftDirection="%s %s" RightDirection="%s %s"/>'
                    % (f(p[0]), f(p[1]), f(l[0]), f(l[1]), f(r[0]), f(r[1])) for p, l, r in pts)
        return ('<Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>%s'
                '</PathPointArray></GeometryPathType></PathGeometry></Properties>' % a)

    # ---------------------------------------------------------------- oggetti
    def rect(self, layer, x, y, w, h, fill=None, stroke=None, stroke_w=0, name=None, opacity=100, content='Unassigned',
             shape='rect'):
        """Riquadro (o ellisse con shape='oval') pieno o filettato."""
        uid = self.uid()
        tr = '<TransparencySetting><BlendingSetting Opacity="%s"/></TransparencySetting>' % f(opacity) \
            if opacity < 100 else ''
        tag, geom = ('Oval', self._oval(x, y, w, h)) if shape == 'oval' else ('Rectangle', self._path(x, y, w, h))
        self.items.append(
            '<%s Self="%s" ItemLayer="%s" Name="%s" ContentType="%s" StrokeWeight="%s" '
            'FillColor="%s" StrokeColor="%s" ItemTransform="1 0 0 1 0 0" Locked="false">%s%s</%s>'
            % (tag, uid, layer, q(name or '$ID/'), content, f(stroke_w * PT), fill or 'Swatch/None',
               stroke or 'Swatch/None', geom, tr, tag))
        return uid

    def image(self, layer, x, y, w, h, data, px_w, px_h, dpi_x, dpi_y, fit='fill', name=None, link_path=None,
              focus=(0.5, 0.5), shape='rect'):
        """Immagine in una cornice x,y,w,h (mm). fit='fill' riempie la cornice (ritaglia), 'fit' la fa stare."""
        uid, iid = self.uid(), self.uid()
        nat_w, nat_h = px_w / dpi_x * 72, px_h / dpi_y * 72        # misura naturale in punti
        fw, fh = w * PT, h * PT
        if fit == 'stretch':                                         # deformata per riempire (sfumature)
            s, sy = fw / nat_w, fh / nat_h
        else:
            s = max(fw / nat_w, fh / nat_h) if fit == 'fill' else min(fw / nat_w, fh / nat_h)
            sy = s
        x0, y0 = self._pt(x, y)
        tx, ty = x0 + (fw - nat_w * s) * focus[0], y0 + (fh - nat_h * sy) * focus[1]
        if link_path:
            content = ('<Link Self="%s" LinkResourceURI="%s" StoredState="Normal" LinkResourceFormat="$ID/JPEG"/>'
                       % (self.uid(), q('file:' + link_path)))
            props = ''
        else:
            content = ''
            props = '<Contents><![CDATA[%s]]></Contents>' % base64.b64encode(data).decode()
        tag, geom = ('Oval', self._oval(x, y, w, h)) if shape == 'oval' else ('Rectangle', self._path(x, y, w, h))
        fmt = ('<TAG Self="%s" ItemLayer="%s" Name="%s" ContentType="GraphicType" StrokeWeight="0" '
               'FillColor="Swatch/None" StrokeColor="Swatch/None" ItemTransform="1 0 0 1 0 0">%s'
               '<FrameFittingOption FittingOnEmptyFrame="%s"/>'
               '<Image Self="%s" ItemTransform="%s 0 0 %s %s %s" ActualPpi="%s %s" EffectivePpi="%s %s">'
               '<Properties><Profile type="string">$ID/None</Profile>%s'
               '<GraphicBounds Left="0" Top="0" Right="%s" Bottom="%s"/></Properties>%s</Image></TAG>').replace('TAG', tag)
        self.items.append(fmt % (
            uid, layer, q(name or '$ID/'), geom,
            {'fill': 'FillProportionally', 'stretch': 'ContentToFrame'}.get(fit, 'Proportionally'),
            iid, f(s), f(sy), f(tx), f(ty), f(dpi_x), f(dpi_y), f(dpi_x / s), f(dpi_y / sy), props,
            f(nat_w), f(nat_h), content))
        return uid

    def text(self, layer, x, y, w, h, paragraphs, name=None, rotate=0, valign='TopAlign', inset_mm=0,
             first_baseline=None, matrix=None, baseline_mm=None):
        """paragraphs: [(stile, testo)] oppure [(stile, [(stile di carattere o None, testo), …])].
        rotate: 0, 90 (dal basso verso l'alto) o -90 (dall'alto verso il basso): x,y,w,h sono la cornice come
        appare sulla pagina, già ruotata. matrix: matrice di rotazione esplicita (solo per le prove)."""
        uid, sid = self.uid(), self.uid('st')
        if rotate in (90, -90) or matrix:
            # la cornice si disegna non ruotata (h×w) attorno all'origine e la si gira attorno al proprio centro
            cx, cy = self._pt(x + w / 2, y + h / 2)
            lw, lh = h * PT, w * PT
            px_, py_ = -lw / 2, -lh / 2
            geom = self._geom([(px_, py_), (px_, py_ + lh), (px_ + lw, py_ + lh), (px_ + lw, py_)])
            m = matrix or (ROT_SU if rotate == 90 else ROT_GIU)
            transform = '%s %s %s' % (m, f(cx), f(cy))
        else:
            geom = self._path(x, y, w, h)
            transform = '1 0 0 1 0 0'
        ins = f(inset_mm * PT)
        fb = ''
        if baseline_mm is not None:      # prima linea di base a distanza fissa dal bordo alto della cornice
            fb = ' FirstBaselineOffset="FixedHeight" MinimumFirstBaselineOffset="%s"' % f(baseline_mm * PT)
        elif first_baseline:
            fb = ' FirstBaselineOffset="%s"' % first_baseline
        self.items.append(
            '<TextFrame Self="%s" ParentStory="%s" ItemLayer="%s" Name="%s" ContentType="TextType" '
            'PreviousTextFrame="n" NextTextFrame="n" FillColor="Swatch/None" StrokeColor="Swatch/None" '
            'StrokeWeight="0" ItemTransform="%s">%s<TextFramePreference TextColumnCount="1" '
            'VerticalJustification="%s" InsetSpacing="%s %s %s %s" AutoSizingType="Off"%s/></TextFrame>'
            % (uid, sid, layer, q(name or '$ID/'), transform, geom, valign, ins, ins, ins, ins, fb))
        body = []
        for i, (style, txt) in enumerate(paragraphs):
            br = '<Br/>' if i < len(paragraphs) - 1 else ''
            runs = txt if isinstance(txt, list) else [(None, txt)]
            parts = []
            for j, (cs, rt) in enumerate(runs):
                lines = str(rt).split('\n')
                content = '<Br/>'.join('<Content>%s</Content>' % q(l) for l in lines)
                if j == len(runs) - 1:
                    content += br
                ref = _sref('CharacterStyle', cs) if cs else 'CharacterStyle/$ID/[No character style]'
                parts.append('<CharacterStyleRange AppliedCharacterStyle="%s">%s</CharacterStyleRange>' % (ref, content))
            body.append('<ParagraphStyleRange AppliedParagraphStyle="%s">%s</ParagraphStyleRange>'
                        % (_sref('ParagraphStyle', style), ''.join(parts)))
        self.stories[sid] = (
            HEAD + '<idPkg:Story %s DOMVersion="%s"><Story Self="%s" AppliedTOCStyle="n" TrackChanges="false" '
            'StoryTitle="$ID/" AppliedNamedGrid="n"><StoryPreference OpticalMarginAlignment="false" '
            'OpticalMarginSize="12" FrameType="TextFrameType" StoryOrientation="Horizontal" '
            'StoryDirection="LeftToRightDirection"/>%s</Story></idPkg:Story>' % (NS, DOM, sid, ''.join(body)))
        return uid

    # ---------------------------------------------------------------- stili
    @staticmethod
    def _attrs(a, para=True):
        """Attributi XML e proprietà di uno stile, solo quelli presenti."""
        at, pr = [], []
        if 'style' in a:
            at.append('FontStyle="%s"' % q(a['style']))
        if 'size' in a:
            at.append('PointSize="%s"' % f(a['size']))
        if 'color' in a:
            at.append('FillColor="Color/%s"' % q(a['color']))
        if 'tracking' in a:
            at.append('Tracking="%s"' % f(a['tracking']))
        if 'caps' in a:
            c = a['caps']
            at.append('Capitalization="%s"' % ('SmallCaps' if c == 'small' else ('AllCaps' if c else 'Normal')))
        if 'kerning' in a:
            at.append('KerningMethod="%s"' % ('$ID/Optical' if a['kerning'] == 'optical' else '$ID/Metric'))
        if 'language' in a:
            pr.append('<AppliedLanguage type="string">%s</AppliedLanguage>' % q(LINGUE.get(a['language'], a['language'])))
        if 'ligatures' in a:
            at.append('Ligatures="%s"' % ('true' if a['ligatures'] else 'false'))
        if 'font' in a:
            pr.append('<AppliedFont type="string">%s</AppliedFont>' % q(a['font']))
        if para:
            if 'align' in a:
                at.append('Justification="%s"' % a['align'])
            if 'space_before' in a:
                at.append('SpaceBefore="%s"' % f(a['space_before'] * PT))
            if 'space_after' in a:
                at.append('SpaceAfter="%s"' % f(a['space_after'] * PT))
            if 'first_indent' in a:
                at.append('FirstLineIndent="%s"' % f(a['first_indent'] * PT))
            if 'left_indent' in a:
                at.append('LeftIndent="%s"' % f(a['left_indent'] * PT))
            if 'hyphenate' in a:
                at.append('Hyphenation="%s"' % ('true' if a['hyphenate'] else 'false'))
            if 'keep_lines' in a:
                k = a['keep_lines']
                at.append('KeepLinesTogether="%s" KeepFirstLines="%d" KeepLastLines="%d"'
                          % ('true' if k else 'false', k or 2, k or 2))
            if 'balance' in a:
                at.append('BalanceRaggedLines="%s"' % ('FullyBalanced' if a['balance'] else 'NoBalancing'))
            if 'leading' in a:
                pr.append('<Leading type="unit">%s</Leading>' % f(a['leading']))
        return ' '.join(at), ''.join(pr)

    def _styles_xml(self):
        ps = []
        for n, (based, a) in self.pstyles.items():
            at, pr = self._attrs(a)
            b = ('<BasedOn type="object">%s</BasedOn>' % _sref('ParagraphStyle', based)) if based else \
                '<BasedOn type="string">$ID/[No paragraph style]</BasedOn>'
            ps.append('<ParagraphStyle Self="%s" Name="%s" Imported="false" NextStyle="%s" %s><Properties>%s%s'
                      '</Properties></ParagraphStyle>' % (_sref('ParagraphStyle', n), q(n), _sref('ParagraphStyle', n),
                                                          at, b, pr))
        cs = []
        for n, (based, a) in self.cstyles.items():
            at, pr = self._attrs(a, para=False)
            b = ('<BasedOn type="object">%s</BasedOn>' % _sref('CharacterStyle', based)) if based else \
                '<BasedOn type="string">$ID/[No character style]</BasedOn>'
            cs.append('<CharacterStyle Self="%s" Name="%s" Imported="false" %s><Properties>%s%s</Properties>'
                      '</CharacterStyle>' % (_sref('CharacterStyle', n), q(n), at, b, pr))
        return (HEAD + '<idPkg:Styles %s DOMVersion="%s">'
                '<RootCharacterStyleGroup Self="u79"><CharacterStyle Self="CharacterStyle/$ID/[No character style]" '
                'Imported="false" Name="$ID/[No character style]"/>%s</RootCharacterStyleGroup>'
                '<RootParagraphStyleGroup Self="u78"><ParagraphStyle Self="ParagraphStyle/$ID/[No paragraph style]" '
                'Name="$ID/[No paragraph style]" PointSize="12" FontStyle="Regular"><Properties>'
                '<Leading type="enumeration">Auto</Leading><AppliedFont type="string">EB Garamond</AppliedFont>'
                '</Properties></ParagraphStyle>%s</RootParagraphStyleGroup>'
                '<RootObjectStyleGroup Self="u97"><ObjectStyle Self="ObjectStyle/$ID/[None]" Name="$ID/[None]"/>'
                '<ObjectStyle Self="ObjectStyle/$ID/[Normal Graphics Frame]" Name="$ID/[Normal Graphics Frame]"/>'
                '<ObjectStyle Self="ObjectStyle/$ID/[Normal Text Frame]" Name="$ID/[Normal Text Frame]"/>'
                '</RootObjectStyleGroup></idPkg:Styles>' % (NS, DOM, ''.join(cs), ''.join(ps)))

    def resolved(self, name):
        """Attributi completi di uno stile di paragrafo, ereditati lungo la catena (per l'anteprima)."""
        based, a = self.pstyles[name]
        out = self.resolved(based) if based else {}
        out.update(a)
        return out

    # ---------------------------------------------------------------- scrittura
    def save(self, path):
        z = zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo('mimetype'), 'application/vnd.adobe.indesign-idml-package',
                   compress_type=zipfile.ZIP_STORED)
        story_ids = list(self.stories)
        layers = ''.join(
            '<Layer Self="%s" Name="%s" Visible="true" Locked="false" IgnoreWrap="false" ShowGuides="true" '
            'LockGuides="false" UI="true" Expendable="true" Printable="%s"><Properties>'
            '<LayerColor type="enumeration">LightBlue</LayerColor></Properties></Layer>'
            % (lid, q(n), 'true' if pr else 'false') for lid, n, pr in self.layers)
        design = (HEAD + '<?aid style="50" type="document" readerVersion="6.0" featureSet="257" product="15.0(209)" ?>\n'
                  '<Document %s DOMVersion="%s" Self="d" StoryList="%s" Name="%s" ZeroPoint="0 0" '
                  'ActiveLayer="%s" CMYKProfile="Coated FOGRA39 (ISO 12647-2:2004)" RGBProfile="sRGB IEC61966-2.1">'
                  '<idPkg:Graphic src="Resources/Graphic.xml"/><idPkg:Fonts src="Resources/Fonts.xml"/>'
                  '<idPkg:Styles src="Resources/Styles.xml"/><idPkg:Preferences src="Resources/Preferences.xml"/>'
                  '%s<idPkg:Spread src="Spreads/Spread_sp1.xml"/><idPkg:BackingStory src="XML/BackingStory.xml"/>'
                  '%s</Document>' % (NS, DOM, ' '.join(story_ids), q(self.name),
                                     self.layers[-1][0] if self.layers else 'ly1', layers,
                                     ''.join('<idPkg:Story src="Stories/Story_%s.xml"/>' % s for s in story_ids)))
        z.writestr('designmap.xml', design)
        colors = ''.join('<Color Self="Color/%s" Model="Process" Space="%s" ColorValue="%s" ColorOverride="Normal" '
                         'AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="%s" '
                         'ColorEditable="true" ColorRemovable="true" Visible="true" SwatchCreatorID="7937"/>'
                         % (q(n), sp, v, q(n)) for n, (sp, v) in self.colors.items())
        z.writestr('Resources/Graphic.xml', HEAD +
                   '<idPkg:Graphic %s DOMVersion="%s">'
                   '<Color Self="Color/Black" Model="Process" Space="CMYK" ColorValue="0 0 0 100" '
                   'ColorOverride="Specialblack" AlternateSpace="NoAlternateColor" AlternateColorValue="" '
                   'Name="Black" ColorEditable="false" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>'
                   '<Color Self="Color/Paper" Model="Process" Space="CMYK" ColorValue="0 0 0 0" '
                   'ColorOverride="Specialpaper" AlternateSpace="NoAlternateColor" AlternateColorValue="" '
                   'Name="Paper" ColorEditable="true" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>'
                   '%s<Swatch Self="Swatch/None" Name="None" ColorEditable="false" ColorRemovable="false" '
                   'Visible="true" SwatchCreatorID="7937"/>'
                   '<StrokeStyle Self="StrokeStyle/$ID/Solid" Name="$ID/Solid"/></idPkg:Graphic>' % (NS, DOM, colors))
        z.writestr('Resources/Fonts.xml', HEAD + '<idPkg:Fonts %s DOMVersion="%s"/>' % (NS, DOM))
        z.writestr('Resources/Styles.xml', self._styles_xml())
        b = f(self.bleed)
        z.writestr('Resources/Preferences.xml', HEAD +
                   '<idPkg:Preferences %s DOMVersion="%s">'
                   '<DocumentPreference PageHeight="%s" PageWidth="%s" PagesPerDocument="1" FacingPages="false" '
                   'DocumentBleedTopOffset="%s" DocumentBleedBottomOffset="%s" DocumentBleedInsideOrLeftOffset="%s" '
                   'DocumentBleedOutsideOrRightOffset="%s" DocumentBleedUniformSize="true" '
                   'PageBinding="LeftToRight" ColumnDirection="Horizontal"/>'
                   '<MarginPreference ColumnCount="1" ColumnGutter="12" Top="0" Bottom="0" Left="0" Right="0"/>'
                   '<ViewPreference HorizontalMeasurementUnits="Millimeters" VerticalMeasurementUnits="Millimeters"/>'
                   '</idPkg:Preferences>' % (NS, DOM, f(self.h), f(self.w), b, b, b, b))
        guides = ''.join('<Guide Self="%s" OverriddenPageItemProps="" Orientation="%s" Location="%s" '
                         'FitToPage="true" ViewThreshold="0" Locked="false" ItemLayer="%s" PageIndex="0" '
                         'GuideType="Ruler" GuideZone="0"/>'
                         % (self.uid('g'), o, f(p * PT), self.layers[-1][0] if self.layers else 'ly1')
                         for o, p in self.guides)
        page = ('<Page Self="pg1" AppliedMaster="n" GeometricBounds="0 0 %s %s" ItemTransform="1 0 0 1 %s %s" '
                'Name="1" MasterPageTransform="1 0 0 1 0 0" OverrideList="" TabOrder="">'
                '<MarginPreference ColumnCount="1" ColumnGutter="12" Top="0" Bottom="0" Left="0" Right="0"/>%s</Page>'
                % (f(self.h), f(self.w), f(-self.w / 2), f(-self.h / 2), guides))
        z.writestr('Spreads/Spread_sp1.xml', HEAD +
                   '<idPkg:Spread %s DOMVersion="%s"><Spread Self="sp1" PageCount="1" BindingLocation="0" '
                   'AllowPageShuffle="true" ItemTransform="1 0 0 1 0 0" ShowMasterItems="true" '
                   'FlattenerOverride="Default">%s%s</Spread></idPkg:Spread>'
                   % (NS, DOM, page, ''.join(self.items)))
        z.writestr('XML/BackingStory.xml', HEAD + '<idPkg:BackingStory %s DOMVersion="%s"><XmlStory Self="ubs" '
                   'AppliedTOCStyle="n" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n">'
                   '<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/$ID/[No paragraph style]">'
                   '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"/>'
                   '</ParagraphStyleRange></XmlStory></idPkg:BackingStory>' % (NS, DOM))
        for sid, xml in self.stories.items():
            z.writestr('Stories/Story_%s.xml' % sid, xml)
        z.close()
