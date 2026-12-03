from pathlib import Path
import re, shutil
root=Path('web_root-Tar1090')
backup=Path('original-web-ui')
backup.mkdir(exist_ok=True)
def source(name):
    old=backup/name
    if not old.exists():
        shutil.copy2(root/name,old)
    return old.read_text(encoding='utf-8-sig')
labels={"(H)ome / Reset Map":"回到接收站并复位地图（H）","All (T)racks":"显示所有飞机的航迹（T）","(P)ersistence mode":"保留暂时失去信号的目标（P）","(I)solate: only show selected aircraft":"只显示已选飞机（I）","(F)ollow":"跟随已选飞机（F）","Toggle Sidebar":"显示或隐藏飞机列表","Expand Sidebar":"展开飞机列表","Show Map":"返回地图","Toggle (L)abels":"显示或隐藏飞机标签（L）","Toggle Label Extensi(O)ns":"显示或隐藏详细标签（O）","Toggle Trac(K) Labels":"显示或隐藏航迹标签（K）","Toggle (M)ultiSelect":"切换多选飞机（M）","Follow a (R)andom plane!":"随机选一架飞机并跟随（R）","only show the U2 and other military planes":"只看标为军用的飞机（U）","Repla(Y)":"回放历史记录（Y）","Search":"查找飞机","Search:":"按飞机信息查找","Filters":"筛选","Columns":"列表列设置","Clear Search":"清除搜索条件","Jump to Airport or Latitude, Longitude:":"按机场代码或经纬度定位地图","Jump":"定位到此处","Clear":"清空","Filter by altitude:":"按高度范围筛选","Filter by source:":"按数据来源筛选","Filter by DB flags:":"按飞机资料标签筛选","Filter":"应用筛选","Reset":"清除筛选","Reset All Settings":"恢复全部默认设置","Total Aircraft:":"当前接收到的飞机：","With Position:":"已解出位置：","Messages:":"接收报文：","History:":"历史位置记录：","History":"查看历史航迹","Play":"播放","stop":"停止回放","Units:&nbsp;&nbsp;":"单位：","Aeronautical":"航空单位","Metric":"公制","Imperial":"英制","Text and Icon size:":"文字和图标大小","Icon size multiplier:":"飞机图标缩放","Ground Vehicles":"地面车辆","Non-ICAO Targets (radar track / airframe unknown)":"无 ICAO 地址的目标","Squawk":"应答机代码","Route":"航线","Reg.:":"注册号：","Airline:":"运营方：","Type:":"机型：","Groundspeed:":"地速：","Baro. Altitude":"气压高度","Vert. Rate":"升降率","Track":"地面航迹角","Pos.:":"位置：","Distance":"距接收站","Source":"数据来源","RSSI":"接收信号强度","Last Pos.":"距上次收到位置","Last Seen":"距上次收到报文","n/a":"暂无"}
labels.update({
    'Toggle Map (B)rightness': '切换底图亮度（B）',
    'Table: only show aircraft in current (V)iew': '飞机列表仅显示当前地图范围内的目标（V）',
    'Searches on the hex ID, callsign, registration, and type.': '按 ICAO 地址、呼号、注册号或机型查找',
    'Search by airport code like KATL, ZBAA, or LAX': '输入机场代码定位',
    'Type Desc.:' : '机型说明：',
    'Aircraft Photo': '飞机照片',
    'WGS84 Altitude': '几何高度（WGS84）',
    'Msg. Rate': '报文速率',
    'Sel. Alt.': '预选高度',
    'Sel. Head.': '预选航向',
    'True Heading': '真航向',
    'Magnetic Heading': '磁航向',
    'Track Rate': '航迹转向率',
    'Nav. Modes': '导航模式',
    'ADS-B Ver.': 'ADS-B 版本',
    'Category': '航空器类别',
    'Date:': '日期：', 'Time:': '时间：', 'UTC Date:': 'UTC 日期：',
    'Speed:': '速度：', 'Set': '应用', 'Standard': '使用标准气压',
    'From Plane': '采用所选飞机的气压设置',
})
html=source('index.html').replace('<html>','<html lang="zh-CN">',1).replace('<title>tar1090</title>','<title>ADS-B 飞机地图 · tar1090</title>')
html=re.sub(r'>([^<>]+)<',lambda m:'>'+labels.get(m[1].strip(),m[1])+'<',html)
html=re.sub(r'title="([^"]*)"',lambda m:'title="'+labels.get(m[1],m[1])+'"',html)
buttons={'U':'军用','H':'回到本站','T':'全部航迹','L':'标签','O':'详细标签','K':'航迹标签','M':'多选','P':'保留目标','I':'只看所选','R':'随机跟随','F':'跟随'}
buttons.update(B='地图亮度', V='仅当前范围')
for key,label in buttons.items():
    html=re.sub(r'(\bid="'+key+r'"[^>]*>\s*<span class="buttonText">)'+key+r'(</span>)',lambda m:m[1]+label+m[2],html)
for key,label in {'settingsCog':'地图设置','fullscreenButton':'切换全屏','trace_back_1d':'前一天','trace_jump_1d':'后一天','leg_prev':'上一段航迹','leg_next':'下一段航迹'}.items():
    if key.startswith(('trace_','leg_')):
        html=re.sub(r'(id="'+key+r'">)[^<]+',lambda m:m[1]+label,html)
    else:
        html=html.replace('id="'+key+'"','id="'+key+'" title="'+label+'"')
html=html.replace('</span>/sec','</span> 条/秒').replace('</span> positions','</span> 个')
html=html.replace('</head>','''<style>
    #header_side { width: calc(90px * var(--SCALE)); }
    #header_side .button { display: block; width: auto; }
    #header_top .button:not(.replayButton) { width: auto; min-width: calc(27px * var(--SCALE)); }
    #header_top .buttonText, #header_side .buttonText { white-space: nowrap; font-size: calc(12px * var(--SCALE)); }
    #settings_infoblock { box-sizing: border-box; max-width: 98vw; }
    #settings_infoblock .settingsColumn { width: calc(260px * var(--SCALE)); vertical-align: top; }
    #settings_infoblock .settingsText { white-space: normal; overflow-wrap: anywhere; }
  </style>
  <link rel="stylesheet" href="adsb-interface.css?v=5">
  </head>''')
for name in ('script.js','planeObject.js'):
    html=html.replace('src="'+name+'"','src="'+name+'?v=zh-cn-9"')
html=html.replace('<!-- MAP_CONTAINER_ANCHOR -->','''<!-- MAP_CONTAINER_ANCHOR -->
        <details id="adsb-status" open>
          <summary><span class="adsb-radar" aria-hidden="true"></span><span>接收状态</span><span id="adsb-status-state" role="status">正在检查</span></summary>
          <div class="adsb-status-body">
            <dl class="adsb-metrics">
              <div><dt>报文总数</dt><dd id="adsb-total">—</dd></div>
              <div><dt>列表目标</dt><dd id="adsb-targets">—</dd></div>
              <div><dt>有坐标</dt><dd id="adsb-positioned">—</dd></div>
            </dl>
            <div class="adsb-recent"><span>最近确认有新报文</span><time id="adsb-last">—</time></div>
            <p id="adsb-status-note">正在读取本机 Dump1090 数据。</p>
            <div class="adsb-actions">
              <button id="adsb-history-open" type="button">历史报文</button>
              <a href="http://127.0.0.1:8769/control" target="_blank" rel="noopener">接收控制</a>
            </div>
            <div class="adsb-online-group">
              <label><input id="adsb-online-toggle" type="checkbox" checked> 显示在线民航</label>
              <p id="adsb-source-legend"><b class="adsb-local-key">本机 ADS-B</b><b class="adsb-online-key">在线民航</b><b class="adsb-military-key">本机军用</b></p>
              <p class="adsb-altitude-hint">民航填色对应地图下方的高度尺。</p>
              <p id="adsb-online-status" role="status"></p>
              <button id="adsb-online-locate" type="button" hidden>查看在线航班位置</button>
            </div>
          </div>
        </details>''',1)
html=html.replace('</body>','''<dialog id="adsb-history-dialog" aria-labelledby="adsb-history-title">
      <button id="adsb-history-close" type="button">关闭</button>
      <h2 id="adsb-history-title">历史报文</h2>
      <form id="adsb-history-form">
        <label>开始 <input type="datetime-local" id="adsb-history-start" required></label>
        <label>结束 <input type="datetime-local" id="adsb-history-end" required></label>
        <button type="submit">查询</button>
        <button type="button" data-history-minutes="15">最近 15 分钟</button>
        <button type="button" data-history-minutes="60">最近 1 小时</button>
        <button type="button" data-history-minutes="1440">最近 24 小时</button>
      </form>
      <p id="adsb-history-info" role="status"></p>
      <table>
        <thead><tr><th>接收时间（本机）</th><th>报文格式（DF）</th><th>原始十六进制报文</th></tr></thead>
        <tbody id="adsb-history-rows"></tbody>
      </table>
      <footer>
        <button id="adsb-history-prev" type="button" disabled>上一页</button>
        <span id="adsb-history-page"></span>
        <button id="adsb-history-next" type="button" disabled>下一页</button>
      </footer>
    </dialog>
    <script src="adsb-status.js?v=1"></script>
    <script src="adsb-history.js?v=1"></script>
    <script src="adsb-local-aircraft.js?v=6"></script>
    <script src="adsb-online.js?v=8"></script>
    <script src="adsb-stale.js?v=3"></script>
  </body>''',1)
(root/'index.html').write_text(html,encoding='utf-8')
js=source('script.js')
settings={
    'moreTableLines1': '提高飞机列表的行数上限',
    'moreTableLines2': '进一步提高飞机列表的行数上限',
    'allTableLines': '取消飞机列表的行数限制',
    'lastLeg': '仅显示最近一段航迹',
    'labelsGeom': '飞机标签显示几何高度',
    'geomUseEGM': '几何高度换算为 EGM96 海拔（加载较慢）',
    'baroUseQNH': '用当地海平面气压（QNH）修正气压高度',
    'utcTimesLive': '实时航迹标签使用 UTC 时间',
    'utcTimesHistoric': '历史航迹标签使用 UTC 时间',
    'windLabelsSlim': '缩小风向风速标签',
    'showLabelUnits': '飞机标签显示单位',
    'shareFilters': '将筛选条件写入页面链接',
    'debugTracks': '在航迹中显示调试信息',
    'debugAll': '显示全部调试信息',
    'SiteCircles': '显示接收站距离圈',
    'updateLocation': '用浏览器定位持续更新当前位置',
    'autoselect': '自动选中飞机',
    'ColoredPlanes': '用颜色区分飞机高度',
    'ColoredTrails': '航迹颜色随飞行高度变化',
    'sidebar_visible': '显示飞机列表',
    'planespottingAPI': '从 planespotting.be 获取飞机照片',
    'planespottersAPI': '从 planespotters.net 获取飞机照片',
    'useRouteAPI': '在线查询出发地与目的地',
    'enableInfoblock': '显示所选飞机的详情面板',
    'wideInfoblock': '加宽飞机详情面板',
    'enableMouseover': '鼠标悬停时显示飞机摘要',
    'webgl': '用 WebGL 绘制飞机图标',
    'darkerColors': '加深飞机图标和航迹的颜色',
    'darkMode': '使用深色界面',
    'MapDim': '调暗底图',
    'altitudeChart': '显示高度颜色图例',
}
setting_pattern=r'(key:\s*"([^"]+)",\s*display:\s*)"([^"]+)"'
def setting_label(match):
    key=match[2]
    label=settings.get(key)
    if label is None and match[3]=='WebGL':
        label=settings['webgl']
    if label is None:
        raise ValueError('Untranslated setting: '+key)
    return match[1]+'"'+label+'"'
js=re.sub(setting_pattern,setting_label,js)
for old,new in {'EGM96 altitude':'几何海拔（EGM96）','Geom. EGM96':'几何海拔（EGM96）','WGS84 altitude':'几何高度（WGS84）','Geom. WGS84':'几何高度（WGS84）','Corr. baro-alt':'修正后的气压高度','Corr. baro.':'修正后的气压高度','Baro. altitude':'气压高度','Barometric':'气压高度'}.items():
    js=js.replace("updateText('"+old+"')","updateText('"+new+"')")
a=js.index('    const cols = planeMan.cols = {};')
b=js.index('    const colsEntries',a)
table=js[a:b]
columns={"Hex ID":"ICAO 地址","Flag":"注册国","Callsign":"呼号","Airline":"运营方","Route":"航线","Registration":"注册号","Type":"机型","Squawk":"应答机代码","Altitude":"高度","Speed":"地速","Max. Speed":"最高地速","Vertical Rate":"升降率","Distance":"距接收站","Max. Distance":"最远距离","Track":"航迹角","Messages":"报文数","Seen":"距上次收到","RSSI":"信号强度","Latitude":"纬度","Longitude":"经度","Source":"数据来源","Mil.":"军用","Wind D.":"风向","Wind S.":"风速"}
table=re.sub(r"(?m)^(\s*text: )([^\n]+)",lambda m:m[1]+re.sub(r"'([^']*)'",lambda x:"'"+columns.get(x[1],x[1])+"'",m[2]),table)
for old,new in {"'Alt.'":"'高度'","'Spd.'":"'地速'","'V. Rate('":"'升降率('","'Dist.'":"'距离'","'Wind'":"'风速'","'Max. '":"'最大'"}.items():
    table=table.replace(old,new)
js=js[:a]+table+js[b:]
for old,new in {"'Range rings'":"'距离圈'","'Site position'":"'接收站位置'","'Aircraft trails'":"'飞机航迹'","'Aircraft positions'":"'飞机位置'","'Loading ...'":"'正在加载…'"}.items():
    js=js.replace(old,new)
circle_begin=js.index('function drawSiteCircle()')
circle_end=js.index('let calcOutlineFeatures',circle_begin)
circles=js[circle_begin:circle_end]
circles=circles.replace("let circleColor = '#000000';","const circleColor = '#7CFC45';")
circles=circles.replace('        circleColor = i < SiteCirclesColors.length ? SiteCirclesColors[i] : circleColor;\n','')
circles=circles.replace("fill: new ol.style.Fill({ color: '#000' }),",
                        "fill: new ol.style.Fill({color: circleColor}),\n"
                        "                stroke: new ol.style.Stroke({color: '#15361E', width: 2.5}),")
js=js[:circle_begin]+circles+js[circle_end:]
icon_start=js.index('    iconLayer = new ol.layer.Vector({')
icon_end=js.index('    layers.push(iconLayer);',icon_start)
icon_layer=js[icon_start:icon_end].replace('declutter: false','declutter: true')
js=js[:icon_start]+icon_layer+js[icon_end:]
(root/'script.js').write_text(js,encoding='utf-8')

planes=source('planeObject.js')
planes=planes.replace('    this.visible = this.checkVisible() && !this.isFiltered();','''    const stale = window.adsbStaleState?.(this);
    this.visible = stale !== "expired" && this.checkVisible() && !this.isFiltered();''',1)
planes=planes.replace('PlaneObject.prototype.updateMarker = function(moved) {','''PlaneObject.prototype.updateMarker = function(moved) {
    if (window.adsbStaleState?.(this)) {
        this.clearMarker();
        return;
    }''',1)
planes=planes.replace('        this.position   = [lon, lat];','        this.position   = [lon, lat];\n        this.adsbLastReportedPosition = [lon, lat];',1)
planes=planes.replace('    if (monochromeMarkers) {','    if (this.military) return hexToHSL("#582B8C");\n    if (monochromeMarkers) {',1)
# Keep aircraft symbols visible even when the map drops overlapping text.
planes=planes.replace('this.markerIcon = new ol.style.Icon({','this.markerIcon = new ol.style.Icon({\n                    declutterMode: "none",')
planes=planes.replace('this.marker.setStyle(this.markerStyle);','''if (style.text && style.image) {
            const icon = new ol.style.Style({image: style.image, zIndex: this.zIndex});
            const label = new ol.style.Style({text: style.text, zIndex: this.zIndex});
            this.marker.setStyle([icon, label]);
        } else {
            this.marker.setStyle(this.markerStyle);
        }''')
icon_begin=planes.index('PlaneObject.prototype.updateIcon = function() {')
icon_end=planes.index('PlaneObject.prototype.processTrace',icon_begin)
icons=planes[icon_begin:icon_end].replace('webgl','nativeWebgl')
icons=icons.replace('function() {','''function(bitmap) {
    const nativeWebgl = webgl && !bitmap && !this.military;
    const markerScale = bitmap ? (bitmap.size / 70) * iconSize : this.scale;
    const markerWidth = bitmap ? bitmap.size * iconSize : this.shape.w * 0.74 * this.scale;''',1)
icons=icons.replace('    let labelText = null;', '''    if (bitmap) svgKey = "local-bitmap:" + bitmap.name + ":" + Boolean(this.military) + ":" + (bitmap.color || "");
    let labelText = null;''',1)
icons=icons.replace('        if (iconCache[svgKey] == undefined) {','''        if (bitmap) {
            this.markerIcon = new ol.style.Icon({
                img: bitmap.image,
                declutterMode: "none",
                scale: markerScale,
                rotation: (Number(this.rotation) || 0) * Math.PI / 180,
                rotateWithView: true,
            });
            this.scaleCache = markerScale;
            this.rotationCache = Number(this.rotation) || 0;
        } else if (iconCache[svgKey] == undefined) {''',1)
icons=icons.replace(" + '!' + this.scale;"," + '!' + markerScale + '!' + Boolean(this.selected);")
icons=icons.replace('this.shape.w *0.5*0.74*this.scale','markerWidth * 0.5').replace('this.shape.w *-0.3*0.74*this.scale','markerWidth * -0.3')
icons=icons.replace('if (style.text && style.image) {','''const frame = style.image && window.adsbSourceFrame?.(this, markerWidth, this.selected && !SelectedAllPlanes);
        if (frame) {
            const markerStyles = [
                new ol.style.Style({image: new ol.style.Icon({img: frame, declutterMode: "none"}), zIndex: this.zIndex - 1}),
                new ol.style.Style({image: style.image, zIndex: this.zIndex}),
            ];
            if (style.text) markerStyles.push(new ol.style.Style({text: style.text, zIndex: this.zIndex}));
            const flag = window.adsbFlagStyle?.(this.icao, markerWidth + 5, this.zIndex + 1);
            if (flag) markerStyles.push(flag);
            this.marker.setStyle(markerStyles);
        } else if (style.text && style.image) {''')
icons=icons.replace('const iconRotation = this.shape.noRotate ? 0 : this.rotation;', 'const iconRotation = !bitmap && this.shape.noRotate ? 0 : Number(this.rotation) || 0;')
icons=icons.replace('if (this.scaleCache != this.scale) {\n        this.scaleCache = this.scale;\n        this.markerIcon.setScale(this.scale);','if (this.scaleCache != markerScale) {\n        this.scaleCache = markerScale;\n        this.markerIcon.setScale(markerScale);')
planes=planes[:icon_begin]+icons+planes[icon_end:]
marker_begin=planes.index('PlaneObject.prototype.updateMarker = function(moved) {')
marker_end=planes.index('// return the styling of the lines',marker_begin)
markers=planes[marker_begin:marker_end]
marker_anchor='    this.strokeWidth = outlineWidth * ((this.selected && !SelectedAllPlanes && !onlySelected) ? 0.85 : 0.7) / this.baseScale;'
before, after=markers.split(marker_anchor,1)
after=after.replace('webgl &&','nativeWebgl &&').replace('!webgl ||','!nativeWebgl ||').replace('if (webgl) {','if (nativeWebgl) {').replace('this.updateIcon();','this.updateIcon(bitmap);')
markers=before+marker_anchor+'''
    const bitmap = window.adsbLocalMarker?.(this);
    const nativeWebgl = webgl && !bitmap && !this.military;
'''+after
planes=planes[:marker_begin]+markers+planes[marker_end:]
(root/'planeObject.js').write_text(planes,encoding='utf-8')
