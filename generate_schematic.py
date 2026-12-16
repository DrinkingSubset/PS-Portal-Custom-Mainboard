#!/usr/bin/env python3
"""Generate PS Portal carrier KiCad schematic (root + 8 hierarchical sheets).
Embeds real symbols from installed KiCad libraries; custom block symbols for TBD parts.
"""
import os, re, uuid, math, glob, sys

PROJ = os.path.expanduser("~/workspace/ps-portal-pcb/kicad/portal-carrier")
LIBDIR = "/usr/share/kicad/symbols"
os.makedirs(PROJ, exist_ok=True)
def U(): return str(uuid.uuid4())
def q(s): return '"' + str(s).replace('\\','\\\\').replace('"','\\"').replace('\n','\\n') + '"'

# ---------- s-expr parsing ----------
def parse(text):
    toks = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)
    pos = 0
    def rd():
        nonlocal pos
        t = toks[pos]; pos += 1
        if t == '(':
            out = []
            while toks[pos] != ')': out.append(rd())
            pos += 1; return out
        if t.startswith('"'): return ('STR', t[1:-1].replace('\\"','"').replace('\\\\','\\'))
        return t
    return rd()

def dump(node, ind=0):
    if isinstance(node, tuple): return q(node[1])
    if isinstance(node, str): return node
    if not node: return "()"
    if node[0]=='uuid' and len(node)==2 and isinstance(node[1],tuple): return f"(uuid {node[1][1]})"
    # leaf-ish: all atoms/strings
    if all(isinstance(x,(str,tuple)) for x in node):
        return "(" + " ".join(dump(x) for x in node) + ")"
    parts = []
    for x in node:
        parts.append(dump(x, ind+1))
    return "(" + parts[0] + "\n" + "\n".join("  "*(ind+1)+p for p in parts[1:]) + "\n" + "  "*ind + ")"

_libcache = {}
def lib_symbol(lib, name):
    """Return (sexpr_node, pins) pins=[(number,name,x,y,angle,unit)] ; node renamed lib:name"""
    if lib not in _libcache:
        path = os.path.join(LIBDIR, lib + ".kicad_sym")
        _libcache[lib] = parse(open(path).read())
    root = _libcache[lib]
    for child in root:
        if isinstance(child, list) and child and child[0] == 'symbol' and isinstance(child[1], tuple) and child[1][1] == name:
            import copy; node = copy.deepcopy(child)
            node[1] = ('STR', f"{lib}:{name}")
            pins = []
            def walk(n, unit=1):
                if isinstance(n, list):
                    if n and n[0] == 'symbol' and isinstance(n[1], tuple):
                        m = re.search(r'_(\d+)_\d+$', n[1][1])
                        if m: unit = int(m.group(1))
                    if n and n[0] == 'pin':
                        at = next(c for c in n if isinstance(c,list) and c[0]=='at')
                        nm = next((c[1][1] for c in n if isinstance(c,list) and c[0]=='name'), '')
                        num = next((c[1][1] for c in n if isinstance(c,list) and c[0]=='number'), '')
                        pins.append((num, nm, float(at[1]), float(at[2]), float(at[3]) if len(at)>3 else 0, unit))
                    for c in n: walk(c, unit)
            walk(node)
            return node, pins
    raise KeyError(f"{lib}:{name} not found")

# ---------- custom block symbols ----------
def block_symbol(libname, pins_left, pins_right, w=30.48):
    """pins: list of names. Returns (node,pins) pin numbers L1..,R1.."""
    nl, nr = len(pins_left), len(pins_right)
    h = max(nl, nr, 2) * 2.54 + 5.08
    top = h/2
    pins = []
    def pin_node(num, name, x, y, ang):
        return ['pin','passive','line',['at',f'{x:.2f}',f'{y:.2f}',str(int(ang))],['length','2.54'],
                ['name',('STR',name),['effects',['font',['size','1.27','1.27']]]],
                ['number',('STR',num),['effects',['font',['size','1.27','1.27']]]]]
    unit_pins = []
    for i,name in enumerate(pins_left):
        y = top - 5.08 - i*2.54; num = f"L{i+1}"
        pins.append((num,name,-w/2-2.54,y,0,1)); unit_pins.append(pin_node(num,name,-w/2-2.54,y,0))
    for i,name in enumerate(pins_right):
        y = top - 5.08 - i*2.54; num = f"R{i+1}"
        pins.append((num,name,w/2+2.54,y,180,1)); unit_pins.append(pin_node(num,name,w/2+2.54,y,180))
    def prop(k,v,y,hide=False):
        e = ['effects',['font',['size','1.27','1.27']]]
        if hide: e.append('hide')
        return ['property',('STR',k),('STR',v),['at','0',f'{y:.2f}','0'],e]
    node = ['symbol',('STR',libname),
        ['pin_names',['offset','1.016']],['in_bom','yes'],['on_board','yes'],
        prop('Reference','U',top+2.54), prop('Value',libname.split(':')[1],-top-2.54),
        prop('Footprint','',0,True), prop('Datasheet','',0,True),
        ['symbol',('STR',libname.split(':')[1]+'_1_1'),
         ['rectangle',['start',f'{-w/2:.2f}',f'{top:.2f}'],['end',f'{w/2:.2f}',f'{-top:.2f}'],
          ['stroke',['width','0.254'],['type','default']],['fill',['type','background']]]] + unit_pins]
    return node, pins

# ---------- sheet builder ----------
class Sheet:
    def __init__(self, name, title):
        self.name=name; self.title=title; self.uuid=U()
        self.libsyms={}   # lib_id -> node
        self.items=[]     # sexpr nodes
        self.refs=GLOBAL_REFS
    def _reg(self, lib_id, node):
        self.libsyms.setdefault(lib_id, node)
    def ref(self, prefix):
        self.refs[prefix]=self.refs.get(prefix,0)+1
        return f"{prefix}{self.refs[prefix]}"
    def place(self, lib, name, x, y, value, prefix='U', footprint='', rot=0, unit=1, ref=None, mpn=''):
        node,pins = lib_symbol(lib,name); lib_id=f"{lib}:{name}"
        self._reg(lib_id,node)
        return self._inst(lib_id,pins,x,y,value,prefix,footprint,rot,unit,ref,mpn)
    def block(self, name, pins_l, pins_r, x, y, value, prefix='U', w=30.48, ref=None, mpn='', footprint=''):
        lib_id=f"PortalBlocks:{name}"
        node,pins = block_symbol(lib_id,pins_l,pins_r,w)
        self._reg(lib_id,node)
        return self._inst(lib_id,pins,x,y,value,prefix,footprint,0,1,ref,mpn)
    def _inst(self, lib_id, pins, x, y, value, prefix, footprint, rot, unit, ref, mpn=''):
        r = ref or self.ref(prefix)
        upins=[p for p in pins if p[5]==unit] or pins
        pin_nodes=[['pin',('STR',p[0]),['uuid',('STR',U())]] for p in upins]
        def prop(k,v,dx,dy,hide=False):
            e=['effects',['font',['size','1.27','1.27']],['justify','left']]
            if hide: e=['effects',['font',['size','1.27','1.27']],'hide']
            return ['property',('STR',k),('STR',v),['at',f'{x+dx:.2f}',f'{y+dy:.2f}','0'],e]
        node=['symbol',['lib_id',('STR',lib_id)],['at',f'{x:.2f}',f'{y:.2f}',str(rot)],['unit',str(unit)],
              ['in_bom','yes'],['on_board','yes'],['dnp','no'],
              ['uuid',('STR',U())],
              prop('Reference',r,2.54,-3.81), prop('Value',value,2.54,0),
              prop('Footprint',footprint,0,0,True), prop('Datasheet','',0,0,True), prop('MPN',mpn,0,0,True)] + pin_nodes + \
             [['instances',['project',('STR','portal-carrier'),
                ['path',('STR','/'+ROOT_UUID+'/'+self.uuid),['reference',('STR',r)],['unit',str(unit)]]]]]
        self.items.append(node)
        # absolute pin positions (rot 0 only used for wired parts)
        abs_pins={}
        for (num,nm,px,py,ang,un) in upins:
            abs_pins.setdefault(nm,[]).append((num,x+px,y-py,ang))
            abs_pins.setdefault('#'+num,[]).append((num,x+px,y-py,ang))
        return r, abs_pins
    def wire_label(self, pin, label, length=3.81):
        """pin=(num,x,y,angle) angle = direction pin points INTO symbol; stub goes opposite"""
        num,x,y,ang = pin
        dx,dy = {0:(-1,0),180:(1,0),90:(0,1),270:(0,-1)}.get(int(ang)%360,(1,0))
        x2,y2 = x+dx*length, y+dy*length
        self.items.append(['wire',['pts',['xy',f'{x:.2f}',f'{y:.2f}'],['xy',f'{x2:.2f}',f'{y2:.2f}']],
                           ['stroke',['width','0'],['type','default']],['uuid',('STR',U())]])
        just = 'right' if dx<0 else 'left'
        if dy!=0: just='left'
        self.items.append(['global_label',('STR',label),['shape','bidirectional'],['at',f'{x2:.2f}',f'{y2:.2f}','0'],
                           ['effects',['font',['size','1.27','1.27']],['justify',just]],['uuid',('STR',U())]])
    def connect(self, pins, labels):
        """pins dict name->[pin]; labels dict name->net (first occurrence)"""
        for nm,net in labels.items():
            k = nm if nm in pins else '#'+nm
            if k in pins: self.wire_label(pins[k][0], net)
    def text(self, x, y, s, size=1.78):
        self.items.append(['text',('STR',s),['at',f'{x:.2f}',f'{y:.2f}','0'],
                           ['effects',['font',['size',str(size),str(size)]],['justify','left','top']],
                           ['uuid',('STR',U())]])
    def no_connect(self, pin):
        num,x,y,ang = pin
        self.items.append(['no_connect',['at',f'{x:.2f}',f'{y:.2f}'],['uuid',('STR',U())]])
    def render(self, root=False):
        tb=['title_block',['title',('STR',self.title)],
            ['company',('STR','PS Portal Custom Mainboard — Jose Juan Paulino')],
            ['comment','1',('STR','Pre-donor starter schematic. [DONOR] = measure from physical unit, do not invent.')],
            ['comment','2',('STR','All parts ordered via PCBWay BOM turnkey. RK3576 module: 8GB RAM, 64-128GB eMMC.')]]
        node=['kicad_sch',['version','20230121'],['generator','portal_gen'],
              ['uuid',('STR',self.uuid)],['paper',('STR','A3')],tb,
              ['lib_symbols']+[self.libsyms[k] for k in sorted(self.libsyms)]] + self.items + \
             [['sheet_instances',['path',('STR','/'),['page',('STR','1')]]]]
        return dump(node)+"\n"

ROOT_UUID = U()
GLOBAL_REFS = {}
sheets = []
def S(name,title):
    s=Sheet(name,title); sheets.append(s); return s

# ================= 01_power =================
s=S('01_power','01_power — USB-C PD, charger, fuel gauge, rails')
s.text(20,15,'01 POWER — USB-C + PD sink controller -> BQ25-class charger/power-path -> VSYS (1S HV cell, nominal 3.87V, charge cutoff 4.45V — photo-confirmed 2026-12-16); BQ27-class fuel gauge at battery.\nVDD_5V is a BOOST from VSYS (review fix #1). Run-while-charging required. Charger MPN MUST support programmable 4.45V charge (not fixed 4.2V); fuel-gauge profile for HV cell; all VSYS loads tolerate up to 4.45V. MPNs proposed 2026-12-16 (see README MPN table). Battery connector [DONOR pinout].')
_,p=s.place('Connector','USB_C_Receptacle_USB2.0_16P',60,60,'USB-C receptacle TYPE-C-31-M-12 (stock position [DONOR])','J','Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12',mpn='TYPE-C-31-M-12')
# label main pins by name if present
for nm,net in [('VBUS','VBUS'),('GND','GND'),('CC1','CC1'),('CC2','CC2'),('D+','USB_DP'),('D-','USB_DM'),('SBU1','USB_SBU1'),('SBU2','USB_SBU2')]:
    if nm in p: s.wire_label(p[nm][0],net)
for num,net in [('B6','USB_DP'),('B7','USB_DM'),('S1','GND')]:
    if '#'+num in p: s.wire_label(p['#'+num][0],net)
# CC Rd resistors
for i,cc in enumerate(['CC1','CC2']):
    _,rp=s.place('Device','R',110,45+i*20,'5.1k Rd (sink)','R','Resistor_SMD:R_0603_1608Metric')
    s.connect(rp,{'1':cc,'2':'GND'})
_,p=s.block('ESD_USB',['VBUS','USB_DP','USB_DM','GND'],['VBUS_P','USB_DP_P','USB_DM_P'],150,60,'USBLC6-2SC6 ESD USB low-cap',mpn='USBLC6-2SC6',footprint='Package_TO_SOT_SMD:SOT-23-6')
s.connect(p,{'VBUS':'VBUS','USB_DP':'USB_DP','USB_DM':'USB_DM','GND':'GND','VBUS_P':'VBUS','USB_DP_P':'USB_DP_SOM','USB_DM_P':'USB_DM_SOM'})
_,p=s.block('Charger_BQ25',['VBUS','GND','I2C_SCL','I2C_SDA','CHG_STAT'],
            ['VSYS','VBAT','SYS_OK'],210,60,'BQ25895RTWR charger/power-path, VREG prog to 4.45V',mpn='BQ25895RTWR',footprint='Package_DFN_QFN:HVQFN-24-1EP_4x4mm_P0.5mm_EP2.5x2.5mm')
s.connect(p,{'VBUS':'VBUS','GND':'GND','I2C_SCL':'I2C_SCL','I2C_SDA':'I2C_SDA','CHG_STAT':'CHG_STAT',
             'VSYS':'VSYS','VBAT':'VBAT','SYS_OK':'SYS_OK'})
# Review fix #4: true USB PD sink controller on CC (5.1k Rd alone = Type-C 5V/3A 15W only)
_,p=s.block('PD_Sink_Ctrl',['CC1','CC2','VBUS','GND'],['PD_STAT'],55,150,'HUSB238A-BB001-QN16R PD sink (GPIO/I2C)',mpn='HUSB238A-BB001-QN16R',footprint='Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.45x1.45mm')
s.connect(p,{'CC1':'CC1','CC2':'CC2','VBUS':'VBUS','GND':'GND','PD_STAT':'PD_STAT'})
s.text(20,175,'PD sink controller negotiates >5V contracts for faster charging / run-while-charging headroom.\nWithout it: 5.1k Rd = Type-C current only, 5V/3A = 15W max. Jose decides if 15W is enough;\nblock stays so the option exists. Exact MPN + VBUS voltage handling TBD vs charger input range.')
_,p=s.block('FuelGauge_BQ27',['VBAT','GND','I2C_SCL','I2C_SDA','NTC'],['FG_ALERT'],225,150,'BQ27220YZFR fuel gauge CEDV — custom 4.45V profile reqd',mpn='BQ27220YZFR (candidate, see README)')
s.connect(p,{'VBAT':'VBAT','GND':'GND','I2C_SCL':'I2C_SCL','I2C_SDA':'I2C_SDA','NTC':'BAT_NTC','FG_ALERT':'FG_ALERT'})
_,p=s.block('BatteryConn_DONOR',['VBAT','GND','BAT_NTC','BAT_ID'],[],140,150,'Battery connector [DONOR type/pinout: B+/B-/NTC/ID?]','J')
s.connect(p,{'VBAT':'VBAT','GND':'GND','BAT_NTC':'BAT_NTC','BAT_ID':'BAT_ID'})
# Review fix #1: VDD_5V MUST be a boost (1S VSYS up to 4.45V < 5V); 3.3V/1.8V stay bucks
for i,(rail,val,mpn) in enumerate([('VDD_5V','TPS61088RHLR BOOST VSYS->5V ~3A','TPS61088RHLR'),
                               ('VDD_3V3','TPS62826DMQR buck 3.3V 3A','TPS62826DMQR'),
                               ('VDD_1V8','TPS62826DMQR buck 1.8V 3A','TPS62826DMQR')]):
    _,p=s.block(('Boost_5V' if rail=='VDD_5V' else 'Buck_'+rail),['VSYS','GND','EN'],[rail],300,45+i*45,val,mpn=mpn)
    s.connect(p,{'VSYS':'VSYS','GND':'GND','EN':'SYS_OK',rail:rail})
    _,cp=s.place('Device','C',360,45+i*45,'100nF','C','Capacitor_SMD:C_0603_1608Metric')
    s.connect(cp,{'1':rail,'2':'GND'})
    _,cp=s.place('Device','C',385,45+i*45,'10uF','C','Capacitor_SMD:C_0603_1608Metric')
    s.connect(cp,{'1':rail,'2':'GND'})
s.text(20,215,'Notes: VDD_5V BOOST feeds motor driver, speaker amps, backlight-boost input, and possibly the SoM\n(if module wants regulated 5V in, size boost ~3A class — module input spec TBD, see 02_som).\nSoM makes own core rails. Ship-mode/low-battery cutoff + soft sequencing TBD.\nSwitching nodes away from RF/MIPI/antenna keep-out.')

# ================= 02_som =================
s=S('02_som','02_som — RK3576 module + SPI NOR bootloader')
s.text(20,15,'02 SOM — RK3576 module: SoC + 8GB RAM + 64-128GB eMMC + Wi-Fi 6/BT ON MODULE (no separate RAM/eMMC chips).\nLead: Seeed reComputer RK3576 8/64. 2x100-pin B2B, pinout TBD from module docs — do not invent.')
som_l=['VSYS_IN','GND','PWR_KEY','RESET_N','UART_TX','UART_RX','I2C_SCL','I2C_SDA','USB_DP_SOM','USB_DM_SOM']
som_r=['MIPI_DSI_CLK_P','MIPI_DSI_CLK_N','MIPI_DSI_D0_P','MIPI_DSI_D0_N','MIPI_DSI_D1_P','MIPI_DSI_D1_N',
       'MIPI_DSI_D2_P','MIPI_DSI_D2_N','MIPI_DSI_D3_P','MIPI_DSI_D3_N','SD_CLK_SOM','SD_CMD_SOM','SD_D0_SOM','SD_D1_SOM','SD_D2_SOM','SD_D3_SOM','SD_CD',
       'I2S_BCLK','I2S_LRCK','I2S_DOUT','BL_PWM','BL_EN','PANEL_RST','TOUCH_INT','TOUCH_RST','RUMBLE_L_PWM','RUMBLE_R_PWM','LED_PWR','LED_CHG','LED_STAT','CHG_STAT','FG_ALERT','ADC_ALERT','GPIO_INT','PD_STAT','BAT_ID','SPI_CLK','SPI_MOSI','SPI_MISO','SPI_CS']
# NOTE (review fix #7): no RF_ANT pins here — Wi-Fi RF never crosses the B2B.
# Antennas connect module U.FL -> stock antenna cables directly (see 07_rf).
# TRIG_L/R also removed: triggers go to the 8-ch ADC on 04_controls (fix #3).
_,p=s.block('RK3576_Module',som_l,som_r,110,110,'RK3576 SoM 8GB/64-128GB (Seeed lead)','U',w=55.88)
for nm in som_l+som_r:
    net={'VSYS_IN':'VSYS'}.get(nm,nm); s.wire_label(p[nm][0],net)
for i in range(3):
    _,cp=s.place('Device','C',45,170+i*18,'100nF','C','Capacitor_SMD:C_0603_1608Metric')
    s.connect(cp,{'1':'VSYS','2':'GND'})
_,cp=s.place('Device','C',70,170,'10uF','C','Capacitor_SMD:C_0603_1608Metric'); s.connect(cp,{'1':'VSYS','2':'GND'})
_,rp=s.place('Device','R',45,235,'10k reset pull-up','R','Resistor_SMD:R_0603_1608Metric'); s.connect(rp,{'1':'VDD_3V3','2':'RESET_N'})
_,cp=s.place('Device','C',70,235,'100nF reset RC','C','Capacitor_SMD:C_0603_1608Metric'); s.connect(cp,{'1':'RESET_N','2':'GND'})
# SPI NOR real symbol: try W25Q128 names
spi_ok=False
for cand in [('Memory_Flash','W25Q32JVSS')]:
    try:
        _,p=s.place(cand[0],cand[1],300,80,'W25Q128JVSIQ SPI NOR 16MB bootloader','U','Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',mpn='W25Q128JVSIQ')
        spi_ok=True; break
    except (KeyError, FileNotFoundError): continue
if spi_ok:
    for num,net in [('1','SPI_CS'),('2','SPI_MISO'),('3','SPI_WP'),('4','GND'),
                    ('5','SPI_MOSI'),('6','SPI_CLK'),('7','SPI_HOLD'),('8','VDD_3V3')]:
        s.wire_label(p['#'+num][0],net)
else:
    _,p=s.block('SPI_NOR',['SPI_CS','SPI_MISO','SPI_WP','GND'],['SPI_MOSI','SPI_CLK','SPI_HOLD','VDD_3V3'],300,80,'SPI NOR SOIC-8 16-32MB TBD')
    for nm in ['SPI_CS','SPI_MISO','SPI_WP','GND','SPI_MOSI','SPI_CLK','SPI_HOLD','VDD_3V3']: s.wire_label(p[nm][0],nm)
for i,net in enumerate(['SPI_CS','SPI_WP','SPI_HOLD']):
    _,rp=s.place('Device','R',360,55+i*20,'10k pull-up','R','Resistor_SMD:R_0603_1608Metric')
    s.connect(rp,{'1':'VDD_3V3','2':net})
_,p=s.block('WP_Jumper',['SPI_WP','GND'],[],360,130,'WP jumper (lock/unlock bootloader)','J')
s.connect(p,{'SPI_WP':'SPI_WP','GND':'GND'})
_,p=s.place('Connector_Generic','Conn_01x08',300,150,'SPI programming header/pogo','J','Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical')
for i,net in enumerate(['VDD_3V3','GND','SPI_CLK','SPI_MOSI','SPI_MISO','SPI_CS','SPI_WP','SPI_HOLD'],1):
    if '#'+str(i) in p: s.wire_label(p['#'+str(i)][0],net)
s.text(20,235,'Bootloader: SPL+U-Boot (recovery menu face) on SPI NOR, soldered SOIC-8, WP jumper, rewrite via menu/USB/clip.\nHold R1 = recovery. A/B recovery slots, MaskROM fallback. Reset/power sequencing per module reference TBD.\n'
               'Module verified to exist (review #6): Seeed reComputer RK3576 module, SKU 100076682 (8GB/64GB),\n55x40mm, 2x100-pin B2B — real SoM, not an SBC. Published pinout still to obtain before layout.\n'
               'Module input voltage spec TBD (review #8): VSYS_IN shown from VSYS (~4V class) as placeholder.\nIf module wants regulated 5V in, feed from VDD_5V boost instead and size boost ~3A class\n(ArmSoM CM5 reference: 4.0V recommended, max 5.5V, 3A peak — Seeed spec may differ; confirm).\n'
               'RF (review fix #7): Wi-Fi antennas connect module U.FL -> stock antenna cables directly.\nNo RF nets on carrier / across B2B. See 07_rf for socket/keep-out planning.')

# ================= 03_display =================
s=S('03_display','03_display — stock MIPI panel [DONOR]')
s.text(20,15,'03 DISPLAY — stock 8in 1080p MIPI-DSI panel reused. Connector/lanes/timings/init/rails/backlight [DONOR].\nTouch controller likely on display flex — no separate touch IC unless donor proves otherwise.')
dl=['MIPI_DSI_CLK_P','MIPI_DSI_CLK_N','MIPI_DSI_D0_P','MIPI_DSI_D0_N','MIPI_DSI_D1_P','MIPI_DSI_D1_N',
    'MIPI_DSI_D2_P','MIPI_DSI_D2_N','MIPI_DSI_D3_P','MIPI_DSI_D3_N','PANEL_VCC','GND','PANEL_RST','TOUCH_SCL','TOUCH_SDA','TOUCH_INT','TOUCH_RST','BL_LED_A','BL_LED_K']
_,p=s.block('DisplayFPC_DONOR',dl,[],110,110,'Display FPC [DONOR type/pitch/pins/lanes]','J',w=45.72)
for nm in dl: s.wire_label(p[nm][0],nm)
_,p=s.block('BacklightBoost',['VDD_5V','GND','BL_PWM','BL_EN'],['BL_LED_A','BL_LED_K'],260,70,'Backlight CC boost ~15-40V TBD [DONOR V/I]')
s.connect(p,{'VDD_5V':'VDD_5V','GND':'GND','BL_PWM':'BL_PWM','BL_EN':'BL_EN','BL_LED_A':'BL_LED_A','BL_LED_K':'BL_LED_K'})
_,p=s.block('PanelRail',['VDD_3V3','GND'],['PANEL_VCC'],260,140,'Panel logic rail TBD [DONOR]')
s.connect(p,{'VDD_3V3':'VDD_3V3','GND':'GND','PANEL_VCC':'PANEL_VCC'})
for i,net in enumerate(['TOUCH_SCL','TOUCH_SDA']):
    _,rp=s.place('Device','R',330,110+i*20,'4.7k I2C pull-up','R','Resistor_SMD:R_0603_1608Metric')
    s.connect(rp,{'1':'VDD_3V3','2':net})
s.text(20,215,'MIPI-DSI 90-100 ohm differential, length-matched pairs. Lane count [DONOR]. Capture init sequence on donor (logic analyzer).')

# ================= 04_controls =================
s=S('04_controls','04_controls — stock controls [DONOR]')
s.text(20,15,'04 CONTROLS — stock controls FPC reused, pinout [DONOR]. Buttons active-low via I2C GPIO expander (review fix #2);\nsticks/triggers analog-or-I2C [DONOR] into 8-ch ADC (fix #3). Adaptive triggers optional v1.')
# Full gamepad button set (~16): D-pad x4, ABXY/cross-circle-square-triangle x4, L1/R1, L3/R3,
# Start/Select(Options/Create), PS/home, touchpad click, mute — exact mapping [DONOR].
btns=[f'CTRL_BTN_{i+1}' for i in range(16)]
cl=btns+['STICK_LX','STICK_LY','STICK_RX','STICK_RY','TRIG_L','TRIG_R','RUMBLE_L_P','RUMBLE_L_N','RUMBLE_R_P','RUMBLE_R_N','VDD_3V3','GND']
_,p=s.block('ControlsFPC_DONOR',cl,[],85,120,'Controls FPC [DONOR pinout]','J',w=40.64)
for nm in cl: s.wire_label(p[nm][0],nm)
# Review fix #2: 16-bit I2C GPIO expander for buttons (internal pull-ups; exact MPN TBD).
# Donor capture confirms whether FPC presents raw buttons (this design) vs encoded I2C/matrix
# (then expander may be dropped / repurposed).
_,p=s.block('GPIOExpander_16b',btns,['I2C_SCL','I2C_SDA','GPIO_INT','VDD_3V3','GND'],205,105,
            'TCA9535PWR 16-bit I2C GPIO expander',mpn='TCA9535PWR',footprint='Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm')
for nm in btns+['I2C_SCL','I2C_SDA','GPIO_INT','VDD_3V3','GND']: s.wire_label(p[nm][0],nm)
s.text(150,150,'Buttons: expander internal pull-ups, active-low, GPIO_INT -> SoM.\n[DONOR] confirm raw buttons vs encoded (I2C/matrix) on FPC.')
# Review fix #3: 6 analog channels (4 stick axes + 2 triggers) -> 8-channel ADC class.
# (Single ADS1115 is 4-ch = short; alternative was 2nd ADS1115 or SoM SARADC for triggers.)
_,p=s.block('ADC_8ch',['STICK_LX','STICK_LY','STICK_RX','STICK_RY','TRIG_L','TRIG_R','I2C_SCL','I2C_SDA','VDD_3V3','GND'],['ADC_ALERT'],330,65,'TLA2528IRTER 8-ch 12-bit I2C ADC, 6 used',mpn='TLA2528IRTER',footprint='Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.45x1.45mm')
for nm in ['STICK_LX','STICK_LY','STICK_RX','STICK_RY','TRIG_L','TRIG_R','I2C_SCL','I2C_SDA','VDD_3V3','GND','ADC_ALERT']: s.wire_label(p[nm][0],nm)
_,p=s.block('MotorDriver_DRV8833',['RUMBLE_L_PWM','RUMBLE_R_PWM','VDD_5V','GND'],['RUMBLE_L_P','RUMBLE_L_N','RUMBLE_R_P','RUMBLE_R_N'],330,165,'DRV8833PWPR dual H-bridge',mpn='DRV8833PWPR',footprint='Package_SO:TSSOP-16_4.4x5mm_P0.65mm')
for nm in ['RUMBLE_L_PWM','RUMBLE_R_PWM','VDD_5V','GND','RUMBLE_L_P','RUMBLE_L_N','RUMBLE_R_P','RUMBLE_R_N']: s.wire_label(p[nm][0],nm)
_,cp=s.place('Device','C',405,165,'47uF motor bulk','C','Capacitor_SMD:C_0805_2012Metric'); s.connect(cp,{'1':'VDD_5V','2':'GND'})
_,cp=s.place('Device','C',430,165,'100nF','C','Capacitor_SMD:C_0603_1608Metric'); s.connect(cp,{'1':'VDD_5V','2':'GND'})

# ================= 05_storage =================
s=S('05_storage','05_storage — external microSD')
s.text(20,15,'05 STORAGE — externally accessible microSD (push-push, shell cutout, edge [DONOR]).\nInternal storage is eMMC on module. Ribbon daughterboard fallback if edge unreachable.')
sd_ok=False
for cand in [('Connector_Card','microSD_Card_Det_Hirose_DM3AT'),('Connector_Card','microSD_HC_Amphenol_101-00341-68'),('Connector_Card','microSD_Card')]:
    try:
        _,p=s.place(cand[0],cand[1],90,90,'DM3AT-SF-PEJM5 microSD push-push','J',mpn='DM3AT-SF-PEJM5',footprint='Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5'); sd_ok=True; break
    except (KeyError, FileNotFoundError): continue
if not sd_ok:
    _,p=s.block('microSD_Socket',['SD_D2','SD_D3','SD_CMD','VDD_3V3','SD_CLK','GND','SD_D0','SD_D1','SD_CD'],[],90,90,'DM3AT-SF-PEJM5 microSD push-push','J',mpn='DM3AT-SF-PEJM5',footprint='Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5')
    for nm in ['SD_D2','SD_D3','SD_CMD','VDD_3V3','SD_CLK','GND','SD_D0','SD_D1','SD_CD']: s.wire_label(p[nm][0],nm)
else:
    # label by pin number generically with SD nets in pin order (verify vs chosen socket datasheet)
    nets=['SD_D2','SD_D3','SD_CMD','VDD_3V3','SD_CLK','GND','SD_D0','SD_D1','SD_CD']
    for i,net in enumerate(nets,1):
        if '#'+str(i) in p: s.wire_label(p['#'+str(i)][0],net)
    s.text(20,150,'NOTE: microSD pin-to-net assignment must be verified against chosen socket datasheet at capture.')
for i,net in enumerate(['SD_CLK','SD_CMD','SD_D0','SD_D1','SD_D2','SD_D3']):
    _,rp=s.place('Device','R',190,45+i*18,'22R series (if needed)','R','Resistor_SMD:R_0603_1608Metric')
    s.connect(rp,{'1':net,'2':net+'_SOM'})
_,p=s.block('ESD_SD',['SD_CLK','SD_CMD','SD_D0','SD_D1','SD_D2','SD_D3','GND'],[],300,90,'TPD4E05U06DQAR ESD microSD (x2 for 6 lines)',mpn='TPD4E05U06DQAR')
for nm in ['SD_CLK','SD_CMD','SD_D0','SD_D1','SD_D2','SD_D3','GND']: s.wire_label(p[nm][0],nm)
_,rp=s.place('Device','R',190,165,'10k card-detect pull-up','R','Resistor_SMD:R_0603_1608Metric')
s.connect(rp,{'1':'VDD_3V3','2':'SD_CD'})
_,cp=s.place('Device','C',240,165,'100nF','C','Capacitor_SMD:C_0603_1608Metric'); s.connect(cp,{'1':'VDD_3V3','2':'GND'})

# ================= 06_audio =================
s=S('06_audio','06_audio — I2S codec, headphones, speakers')
s.text(20,15,'06 AUDIO — I2S codec + headphone amp to stock 3.5mm position; speaker amps. Speaker spec [DONOR].')
_,p=s.block('AudioCodec',['I2S_BCLK','I2S_LRCK','I2S_DOUT','I2C_SCL','I2C_SDA','VDD_3V3','GND'],['HP_L','HP_R','SPK_L_P','SPK_L_N','SPK_R_P','SPK_R_N'],110,90,'ES8388 I2S codec + HP amp (MCLK TBD vs module)',mpn='ES8388',footprint='Package_SO:SSOP-28_5.3x10.2mm_P0.65mm')
for nm in ['I2S_BCLK','I2S_LRCK','I2S_DOUT','I2C_SCL','I2C_SDA','VDD_3V3','GND','HP_L','HP_R','SPK_L_P','SPK_L_N','SPK_R_P','SPK_R_N']: s.wire_label(p[nm][0],nm)
_,p=s.block('HeadphoneAmp',['HP_L','HP_R','VDD_3V3','GND'],['HP_L_OUT','HP_R_OUT'],240,60,'ES8388 internal HP amp — ext amp only if needed TBD')
for nm in ['HP_L','HP_R','VDD_3V3','GND','HP_L_OUT','HP_R_OUT']: s.wire_label(p[nm][0],nm)
jack_ok=False
for cand in [('Connector_Audio','AudioJack3'),('Connector','AudioJack3'),('Connector_Audio','AudioJack4')]:
    try:
        _,p=s.place(cand[0],cand[1],330,60,'3.5mm jack SJ-3523-SMT (stock position [DONOR], verify pads)','J','Connector_Audio:Jack_3.5mm_CUI_SJ-3523-SMT_Horizontal',mpn='SJ-3523-SMT'); jack_ok=True; break
    except (KeyError, FileNotFoundError): continue
if not jack_ok:
    _,p=s.block('HeadphoneJack',['HP_L_OUT','HP_R_OUT','GND','HP_DETECT'],[],330,60,'3.5mm jack [DONOR position]','J')
    for nm in ['HP_L_OUT','HP_R_OUT','GND','HP_DETECT']: s.wire_label(p[nm][0],nm)
else:
    for num,net in [('T','HP_L_OUT'),('R','HP_R_OUT'),('S','GND')]:
        s.wire_label(p['#'+num][0],net)
for i,side in enumerate(['L','R']):
    _,p=s.block(f'SpeakerAmp_{side}',[f'SPK_{side}_P',f'SPK_{side}_N','VDD_5V','GND'],[f'SPK_{side}_OUT_P',f'SPK_{side}_OUT_N'],240,130+i*55,f'PAM8403DR speaker amp {side} [DONOR speaker spec]',mpn='PAM8403DR',footprint='Package_SO:SOIC-16_3.9x9.9mm_P1.27mm')
    for nm in [f'SPK_{side}_P',f'SPK_{side}_N','VDD_5V','GND',f'SPK_{side}_OUT_P',f'SPK_{side}_OUT_N']: s.wire_label(p[nm][0],nm)
    _,p=s.block(f'Speaker_{side}',[f'SPK_{side}_OUT_P',f'SPK_{side}_OUT_N'],[],350,130+i*55,f'Stock speaker {side} [DONOR]','SP')
    s.wire_label(p[f'SPK_{side}_OUT_P'][0],f'SPK_{side}_OUT_P'); s.wire_label(p[f'SPK_{side}_OUT_N'][0],f'SPK_{side}_OUT_N')

# ================= 07_rf =================
s=S('07_rf','07_rf — stock antennas intact, Wi-Fi 6')
s.text(20,15,'07 RF — Wi-Fi 6/BT on module. Stock antennas INTACT, unmodified; carrier designed around them.\nReview fix #7: RF path is module U.FL pigtails -> stock antenna cables DIRECTLY.\nNo RF nets on the carrier and none across the B2B connector (lossy/wrong). This sheet is\nmechanical/keep-out planning only; socket blocks below carry no RF net (shield/ground only).')
for i,label in [(0,'ANT0-Top'),(1,'ANT1-Left'),(2,'ANT2-Right')]:
    _,p=s.block(f'AntennaSocket{i}_DONOR',['SHIELD_GND'],[],90,55+i*50,f'Stock antenna {label} ZXX20B8 [DONOR feed/X/Y] — mechanical only','J')
    s.wire_label(p['SHIELD_GND'][0],'GND')
s.text(190,60,'THREE stock antennas photo-confirmed 2026-12-16: ANT0-Top, ANT1-Left, ANT2-Right (ZXX20B8).\nDo NOT assume all 3 are Wi-Fi feeds — assignment (Wi-Fi/BT/diversity/other) is [DONOR].\nModule U.FL/I-PEX -> stock antenna feeds directly, if variant/count match\n(confirm on donor + module docs: feed type, count, cable lengths, element mounts).\nSpring/pressure contact pads everywhere (Jose, 2026-12-16): carrier must replicate\ncontact pads/fingers at exact X/Y — contact map is a blocking donor capture.\n'
               'Carrier keeps only: socket/keep-out planning (no pour/shields/battery/spreader\nin antenna zones), stock element positions/mounts unchanged.\n'
               'Fallbacks if U.FL variant/count mismatch: matching pigtail/socket arrangement\n(still no RF across B2B), carrier Wi-Fi 6 module (SDIO/PCIe, would need its own\n50-ohm RF design then), or Wi-Fi 6-rated flex antennas in stock spots.\n'
               'Keep antenna zones away from MIPI/USB high-speed lines and switching nodes.')

# ================= 08_io_misc =================
s=S('08_io_misc','08_io_misc — debug, LEDs, buttons')
s.text(20,15,'08 IO/MISC — debug UART, status LEDs, power/volume inputs, test points.')
_,p=s.place('Connector_Generic','Conn_01x04',70,70,'Debug UART header','J','Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical')
for i,net in enumerate(['VDD_3V3','GND','UART_TX','UART_RX'],1):
    if '#'+str(i) in p: s.wire_label(p['#'+str(i)][0],net)
for i,net in enumerate(['LED_PWR','LED_CHG','LED_STAT']):
    _,rp=s.place('Device','R',150,50+i*30,'1k LED resistor','R','Resistor_SMD:R_0603_1608Metric')
    s.connect(rp,{'1':net,'2':net+'_A'})
    _,lp=s.place('Device','LED',195,50+i*30,f'Status LED {net}','D','LED_SMD:LED_0603_1608Metric')
    s.connect(lp,{'A':net+'_A','K':'GND','1':net+'_A','2':'GND'})
for i,net in enumerate(['PWR_KEY','VOL_UP','VOL_DN']):
    _,rp=s.place('Device','R',280,50+i*30,'10k pull-up','R','Resistor_SMD:R_0603_1608Metric')
    s.connect(rp,{'1':'VDD_3V3','2':net})
    _,p=s.block(f'Button_{net}',[net,'GND'],[],340,50+i*30,f'{net} button input [DONOR mech]','SW')
    s.wire_label(p[net][0],net); s.wire_label(p['GND'][0],'GND')
for i,net in enumerate(['VSYS','VBAT','VDD_3V3','GND','UART_TX','I2C_SCL']):
    _,p=s.block(f'TestPoint_{net}',[net],[],150,165+i*16,f'TP {net}','TP')
    s.wire_label(p[net][0],net)

# ================= root sheet =================
root=Sheet('portal-carrier','PS Portal Custom Carrier — Root')
root.uuid=ROOT_UUID
root.text(20,15,'PS PORTAL CUSTOM CARRIER — RK3576 SoM (8GB RAM, 64-128GB eMMC, Wi-Fi 6 on module)\nPre-donor starter schematic. [DONOR] items measured from physical unit — do not invent.\nAll parts via PCBWay BOM turnkey. Board outline/shape [DONOR].')
y=45
for sh in sheets:
    node=['sheet',['at','40',f'{y:.2f}'],['size','90','28'],
          ['stroke',['width','0.1524'],['type','solid']],['fill',['color','0','0','0','0.0000']],
          ['uuid',('STR',sh.uuid)],
          ['property',('STR','Sheetname'),('STR',sh.name),['at','40',f'{y-1:.2f}','0'],
           ['effects',['font',['size','1.27','1.27']],['justify','left','bottom']]],
          ['property',('STR','Sheetfile'),('STR',sh.name+'.kicad_sch'),['at','40',f'{y+29:.2f}','0'],
           ['effects',['font',['size','1.27','1.27']],['justify','left','top']]],
          ['instances',['project',('STR','portal-carrier'),
            ['path',('STR','/'+ROOT_UUID),['page',('STR',str(sheets.index(sh)+2))]]]]]
    root.items.append(node); y+=38

for sh in sheets:
    open(os.path.join(PROJ,sh.name+'.kicad_sch'),'w').write(sh.render())
open(os.path.join(PROJ,'portal-carrier.kicad_sch'),'w').write(root.render(root=True))

pro = """{
  "board": {"design_settings": {"defaults": {}}, "layer_presets": [], "viewports": []},
  "boards": [],
  "cvpcb": {"equivalence_files": []},
  "erc": {"erc_exclusions": [], "meta": {"version": 0}, "pin_map": [], "rule_severities": {}},
  "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
  "meta": {"filename": "portal-carrier.kicad_pro", "version": 1},
  "net_settings": {"classes": [{"bus_width": 12, "clearance": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1, "name": "Default", "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647, "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3, "wire_width": 6}], "meta": {"version": 3}, "net_colors": null, "netclass_assignments": null, "netclass_patterns": []},
  "pcbnew": {"last_paths": {"gencad": "", "idf": "", "netlist": "", "plot": "", "pos_files": "", "specctra_dsn": "", "step": "", "svg": "", "vrml": ""}, "page_layout_descr_file": ""},
  "schematic": {"annotate_start_num": 0, "drawing": {"default_line_thickness": 6.0, "default_text_size": 1.5, "field_names": [], "intersheets_ref_own_page": false, "intersheets_ref_prefix": "", "intersheets_ref_short": false, "intersheets_ref_show": false, "intersheets_ref_suffix": "", "junction_size_choice": 3, "label_size_ratio": 0.375, "operating_point_overlay_i_max": 0.0, "operating_point_overlay_i_min": 0.0, "operating_point_overlay_v_max": 0.0, "operating_point_overlay_v_min": 0.0, "overbar_offset_ratio": 1.23, "pin_symbol_size": 25.0, "text_offset_ratio": 0.15}, "legacy_lib_dir": "", "legacy_lib_list": [], "meta": {"version": 1}, "net_format_name": "", "page_layout_descr_file": "", "plot_directory": "", "spice_current_sheet_as_root": true, "spice_external_command": "spice \\"%I\\"", "subpart_first_id": 65, "subpart_id_separator": 0},
  "sheets": [__SHEETS__],
  "text_variables": {}
}
""".replace("__SHEETS__", ",\n    ".join('["%s", "%s"]' % (sh.uuid, sh.name) for sh in sheets))
open(os.path.join(PROJ,'portal-carrier.kicad_pro'),'w').write(pro)
print("generated", len(sheets), "sheets + root in", PROJ)
