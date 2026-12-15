"""Extra pieces cut from the character sheets and profile cards (beyond the main body / face).

kind:
  pose   transparent full body (side / back view)
  bust   transparent bust with an expression (fills the frame in reaction shots)
  panel  rectangular picture with its own background (eye close-ups, details, card art):
         used as a framed card that pops in
mood:  what the expression reads as, used to match it to the lyric
  calm / joy / wink / soft (eyes closed, gentle) / cool
"""

# name: (char, kind, mood, sheet, crop box (x0, y0, x1, y1))
LIBRARY = {
    # AZURE
    'azure_side':   ('azure', 'pose',  'calm', 'sheet_e.webp', (185, 10, 300, 525)),
    'azure_back':   ('azure', 'pose',  'calm', 'sheet_e.webp', (300, 10, 422, 525)),
    'azure_think':  ('azure', 'bust',  'cool', 'sheet_c.webp', (438, 0, 640, 330)),
    'azure_wink':   ('azure', 'bust',  'wink', 'sheet_e.webp', (256, 758, 420, 960)),
    'azure_soft':   ('azure', 'bust',  'soft', 'sheet_d.webp', (600, 238, 742, 398)),
    'azure_big':    ('azure', 'bust',  'calm', 'sheet_h.webp', (0, 572, 232, 808)),
    'azure_eye':    ('azure', 'panel', 'eye',  'sheet_h.webp', (28, 1014, 162, 1110)),
    'azure_glasses': ('azure', 'panel', 'item', 'sheet_h.webp', (170, 1014, 302, 1110)),
    # RURI
    'ruri_side':    ('ruri', 'pose',  'calm', 'sheet_e.webp', (628, 20, 772, 535)),
    'ruri_back':    ('ruri', 'pose',  'calm', 'sheet_g.webp', (1098, 10, 1202, 500)),
    'ruri_reach':   ('ruri', 'bust',  'joy',  'sheet_c.webp', (1196, 0, 1500, 302)),
    'ruri_wink':    ('ruri', 'bust',  'wink', 'sheet_f.webp', (1330, 18, 1492, 192)),
    'ruri_joy':     ('ruri', 'bust',  'joy',  'sheet_h.webp', (330, 572, 612, 880)),
    'ruri_eye':     ('ruri', 'panel', 'eye',  'sheet_h.webp', (332, 1014, 458, 1110)),
    # SERA
    'sera_side':    ('sera', 'pose',  'calm', 'sheet_g.webp', (250, 515, 335, 1000)),
    'sera_back':    ('sera', 'pose',  'calm', 'sheet_g.webp', (372, 515, 505, 1000)),
    'sera_soft':    ('sera', 'bust',  'soft', 'sheet_g.webp', (500, 738, 735, 1000)),
    'sera_shy':     ('sera', 'bust',  'calm', 'sheet_c.webp', (460, 500, 748, 822)),
    'sera_big':     ('sera', 'bust',  'calm', 'sheet_h.webp', (610, 572, 905, 850)),
    'sera_eye':     ('sera', 'panel', 'eye',  'sheet_h.webp', (798, 1014, 910, 1110)),
    'sera_flower':  ('sera', 'panel', 'item', 'sheet_h.webp', (640, 1014, 772, 1110)),
    # HANA
    'hana_side':    ('hana', 'pose',  'calm', 'sheet_f.webp', (928, 505, 1012, 992)),
    'hana_back':    ('hana', 'pose',  'calm', 'sheet_f.webp', (1015, 508, 1142, 992)),
    'hana_wink':    ('hana', 'bust',  'wink', 'sheet_c.webp', (1158, 500, 1492, 815)),
    'hana_peace':   ('hana', 'bust',  'joy',  'sheet_e.webp', (1222, 525, 1500, 820)),
    'hana_smile':   ('hana', 'bust',  'calm', 'sheet_f.webp', (1180, 505, 1352, 748)),
    'hana_big':     ('hana', 'bust',  'joy',  'sheet_h.webp', (905, 568, 1112, 1000)),
    'hana_eye':     ('hana', 'panel', 'eye',  'sheet_h.webp', (965, 1014, 1068, 1110)),
    'hana_ribbon':  ('hana', 'panel', 'item', 'sheet_h.webp', (1084, 1014, 1200, 1110)),
    # MIYU: only her profile card has more than the lineup picture
    'miyu_portrait': ('miyu', 'panel', 'cool', 'card_miyu.webp', (0, 84, 315, 352)),
    'miyu_e1':      ('miyu', 'panel', 'calm', 'card_miyu.webp', (16, 822, 152, 905)),
    'miyu_e2':      ('miyu', 'panel', 'cool', 'card_miyu.webp', (158, 822, 294, 905)),
    'miyu_e3':      ('miyu', 'panel', 'soft', 'card_miyu.webp', (16, 909, 152, 994)),
    'miyu_e4':      ('miyu', 'panel', 'calm', 'card_miyu.webp', (158, 909, 294, 994)),
    # profile card portraits of the others (picture part only, no text)
    'ruri_card':    ('ruri', 'panel', 'joy',  'card_ruri.webp', (0, 0, 324, 330)),
    'sera_card':    ('sera', 'panel', 'calm', 'card_sera.webp', (0, 0, 323, 330)),
    'hana_card':    ('hana', 'panel', 'wink', 'card_hana.webp', (0, 135, 315, 345)),
}
