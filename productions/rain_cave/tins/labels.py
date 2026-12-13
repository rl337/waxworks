"""Original vector identities; illustration, badges and type remain editable SVG."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from packaging_details import information_panel

def label_svg(key):
    if key=='lowbank':
        height=512
        panel='''<rect width="512" height="512" fill="#fff0cf"/>
<path d="M0 0H512V144Q256 182 0 144Z" fill="#28563d"/>
<circle cx="256" cy="43" r="27" fill="#f6c76b"/><circle cx="256" cy="43" r="21" fill="none" stroke="#28563d" stroke-width="2"/>
<path d="M244 51V34H250V46H267V51Z" fill="#28563d"/><path d="M256 33Q268 23 273 34Q263 41 256 33" fill="#28563d"/>
<text x="256" y="119" fill="#fff0cf" font-family="Georgia,serif" font-size="63" font-weight="bold">Lowbank</text>
<circle cx="256" cy="294" r="116" fill="#f5cf78"/><circle cx="256" cy="294" r="105" fill="none" stroke="#fff5dd" stroke-width="3"/>
<path d="M260 221C196 191 151 247 168 306C175 337 204 355 246 366C283 346 318 322 317 284C318 239 287 211 260 221Z" fill="url(#peach)" stroke="#d76b39" stroke-width="2"/>
<path d="M256 227Q232 281 247 355" fill="none" stroke="#d65d38" stroke-width="3"/>
<path d="M258 226Q254 206 268 194" fill="none" stroke="#68442c" stroke-width="6"/>
<path d="M260 211Q283 172 318 198Q295 224 260 211Z" fill="#3c7845"/><path d="M264 210L307 197" stroke="#99ae5d" stroke-width="2"/>
<ellipse cx="306" cy="319" rx="55" ry="64" transform="rotate(23 306 319)" fill="#f8b14e" stroke="#e57937" stroke-width="4"/>
<ellipse cx="306" cy="319" rx="25" ry="35" transform="rotate(23 306 319)" fill="#98512d"/><path d="M300 297Q322 310 299 342M310 293Q288 316 315 337" stroke="#d39851" stroke-width="3" fill="none"/>
<text x="256" y="436" fill="#28563d" font-size="31" font-weight="bold" letter-spacing="3">PEACH HALVES</text>
<text x="256" y="470" fill="#7a6237" font-size="19" letter-spacing="3">ORCHARD FRUIT • IN JUICE</text>'''
    elif key=='towpath':
        height=512
        panel='''<rect width="512" height="512" fill="#b8442f"/><path d="M0 35H512M0 477H512" stroke="#e6814c" stroke-width="12"/>
<circle cx="256" cy="227" r="170" fill="#f6e4b5"/><circle cx="256" cy="227" r="154" fill="none" stroke="#b8442f" stroke-width="5"/>
<path d="M191 137V112Q256 53 321 112V137M207 137V114M240 137V98M273 137V98M305 137V114" fill="none" stroke="#973b2b" stroke-width="9"/>
<text x="256" y="223" fill="#8a3127" font-family="Georgia,serif" font-weight="bold" font-size="62">Towpath</text>
<text x="256" y="266" fill="#8a3127" font-size="29" font-weight="bold">BAKED BEANS</text>
<path d="M202 301C164 296 166 351 201 349C222 349 216 329 207 325C193 319 223 309 202 301M267 299C229 294 231 349 266 347C287 347 281 327 272 323C258 317 288 307 267 299M324 302C286 297 288 352 323 350C344 350 338 330 329 326C315 320 345 310 324 302" fill="#d37c3c" stroke="#8f3b27" stroke-width="3"/>
<text x="256" y="443" fill="#fff0c9" font-size="21" letter-spacing="4">RICH TOMATO SAUCE</text>'''
    elif key=='nightshift':
        height=512
        panel='''<rect width="512" height="512" fill="#172a3b"/><path d="M25 0V512M487 0V512" stroke="#43606b" stroke-width="2"/>
<circle cx="256" cy="143" r="87" fill="none" stroke="#cda564" stroke-width="3"/><circle cx="256" cy="143" r="74" fill="#d6ad69"/>
<circle cx="286" cy="122" r="68" fill="#172a3b"/>
<path d="M310 76L315 90L329 95L315 100L310 114L305 100L291 95L305 90Z" fill="#f5d79a"/>
<ellipse cx="256" cy="169" rx="24" ry="35" transform="rotate(28 256 169)" fill="#785139" stroke="#e1be7d" stroke-width="3"/><path d="M266 140Q235 165 249 196" fill="none" stroke="#e1be7d" stroke-width="3"/>
<text x="256" y="296" fill="#f4e2ba" font-size="55" font-weight="bold" letter-spacing="5">NIGHT</text><text x="256" y="352" fill="#f4e2ba" font-size="55" font-weight="bold" letter-spacing="5">SHIFT</text>
<path d="M130 381H382" stroke="#cda564" stroke-width="2"/><text x="256" y="421" fill="#d6ad69" font-size="24" letter-spacing="3">GROUND COFFEE</text><text x="256" y="465" fill="#9cafb8" font-size="18" letter-spacing="4">DARK ROAST • RIVER CITY</text>'''
    else:
        height=180
        panel='''<rect width="512" height="180" fill="#e8f0e9"/><path d="M0 0H512V16H0ZM0 164H512V180H0Z" fill="#1c5263"/>
<circle cx="83" cy="90" r="57" fill="#1c5263"/><circle cx="83" cy="90" r="49" fill="none" stroke="#99c7c5" stroke-width="2"/>
<path d="M44 91Q80 52 108 91Q80 124 44 91M107 91L126 72V108Z" fill="#e9ecce"/><circle cx="57" cy="87" r="3" fill="#1c5263"/>
<text x="321" y="89" fill="#1c5263" font-family="Georgia,serif" font-weight="bold" font-style="italic" font-size="51">Shallows</text><text x="321" y="125" fill="#1c5263" font-size="22" letter-spacing="3">SMOKED SPRATS</text>
<path d="M164 145Q191 135 218 145T272 145T326 145T380 145T434 145T488 145" fill="none" stroke="#4e8a93" stroke-width="3"/>'''
    defs='''<defs><radialGradient id="peach" cx="30%" cy="30%" r="80%"><stop stop-color="#ffe195"/><stop offset=".55" stop-color="#f7ae50"/><stop offset="1" stop-color="#e9754b"/></radialGradient></defs>'''
    specs={
        'lowbank':('Lowbank','Peaches, apple juice, water, citric acid.',48,[('Fat','0 g'),('Carbohydrate','11 g'),('Sugars','10 g'),('Protein','0.5 g'),('Salt','0.01 g')],'Per 100 g drained fruit','NET 820 g / DRAINED 480 g','Refrigerate after opening. Use within 2 days.'),
        'towpath':('Towpath','Haricot beans, tomatoes, water, sugar, salt.',82,[('Fat','0.5 g'),('Carbohydrate','14 g'),('Sugars','5 g'),('Protein','4.5 g'),('Salt','0.6 g')],'Per 100 g','NET 400 g','Heat gently. Refrigerate after opening.'),
        'nightshift':('Night Shift','Roasted ground coffee.',2,[('Fat','0 g'),('Carbohydrate','0 g'),('Sugars','0 g'),('Protein','0.3 g'),('Salt','0 g')],'Per 240 ml brewed, without milk or sugar','NET 500 g','Store airtight in a cool, dry place.'),
        'shallows':('Shallows','Sprats (FISH), sunflower oil, salt.',220,[('Fat','16 g'),('Carbohydrate','0 g'),('Sugars','0 g'),('Protein','19 g'),('Salt','1.2 g')],'Per 100 g drained fish','NET 125 g / DRAINED 90 g','Refrigerate after opening. Use within 2 days.')}
    back=information_panel(*specs[key])
    panels=f'<g>{panel}</g><g transform="translate(512,0) scale(1,{height/512})">{back}</g><g transform="translate(1024,0)">{panel}</g>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1536" height="{height}" viewBox="0 0 1536 {height}">{defs}<g font-family="sans-serif" text-anchor="middle">'+panels+'</g></svg>'
