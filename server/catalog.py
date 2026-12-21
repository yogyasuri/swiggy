"""Structured demo catalogue.

Restaurants, dishes, prices, ratings and nutrition are fictional and exist only
to drive the prototype. No real restaurant's data is represented.
Nutrition `src`: "declared" = the (demo) restaurant supplied it,
"estimate" = recipe-based estimate, None = unknown and shown as such.
"""

ORS = [
 # id, name, cuisines, area, lat, lng, rating, ratings, cost2, prep, pure veg, open, pass_ok, art
 ("r1","Tiffin Theory",["South Indian","Breakfast"],"Koramangala",12.9362,77.6225,4.5,"3.1K+",150,9,1,1,1,"dosa"),
 ("r2","Dabba & Co.",["North Indian","Thali"],"Koramangala",12.9322,77.6161,4.4,"2.4K+",220,14,1,1,1,"thali"),
 ("r3","Handi House",["Biryani","Mughlai"],"Ejipura",12.9401,77.6278,4.3,"5.6K+",350,18,0,1,1,"biryani"),
 ("r4","Roll Call",["Rolls","Fast Food"],"Koramangala",12.9339,77.6249,4.2,"1.9K+",240,10,0,1,1,"roll"),
 ("r5","Macro Bowl Kitchen",["Healthy","Salads"],"HSR Layout",12.9189,77.6402,4.6,"1.2K+",380,12,0,1,0,"bowl"),
 ("r6","Wok This Way",["Chinese","Asian"],"BTM Layout",12.9201,77.6123,4.1,"2.8K+",280,13,0,1,1,"noodles"),
 ("r7","Paratha Post",["North Indian","Breakfast"],"BTM Layout",12.9155,77.6078,4.3,"1.6K+",180,11,1,1,1,"paratha"),
 ("r8","Slice Society",["Pizza","Italian"],"HSR Layout",12.9147,77.6380,4.2,"3.3K+",420,16,0,1,0,"pizza"),
 ("r9","Stacked",["Burgers","Fast Food"],"Koramangala",12.9298,77.6275,4.0,"2.2K+",300,11,0,1,1,"burger"),
 ("r10","Meals Mane",["Andhra","South Indian"],"BTM Layout",12.9179,77.6149,4.4,"4.0K+",240,12,0,1,1,"thali"),
 ("r11","Chai & Chillies",["Cafe","Snacks"],"Koramangala",12.9355,77.6183,4.3,"1.4K+",140,7,1,1,1,"cup"),
 ("r12","Kebab Junction",["Mughlai","Kebab"],"Ejipura",12.9412,77.6312,4.1,"900+",360,19,0,0,0,"kebab"),
 ("r13","Pind Rasoi",["North Indian","Punjabi"],"Jayanagar",12.9291,77.5921,4.2,"2.0K+",320,16,0,1,1,"curry"),
 ("r14","Sweet Spot Desserts",["Desserts","Ice Cream"],"Koramangala",12.9330,77.6215,4.5,"1.1K+",200,6,1,1,0,"dessert"),
]

# name, price, diet (v/n/e), category, art, kcal, protein, carbs, fat, src(d/e/-), tags, description
# tags: f filling, s spicy, l light, b beverage, d dessert, * popular, x sold out, 2..4 serves
M = {
"r1":[
 ("Idli Vada Combo",65,"v","Breakfast","idli",340,11,56,8,"e","l*","Two idlis, one vada, sambar and two chutneys"),
 ("Masala Dosa",80,"v","Dosa","dosa",410,9,62,14,"d","f*","Crisp dosa with spiced potato filling"),
 ("Podi Ghee Dosa",95,"v","Dosa","dosa",450,10,60,18,"e","fs","Gunpowder podi and ghee"),
 ("Rava Onion Dosa",90,"v","Dosa","dosa",380,8,55,14,"e","","Lacy semolina dosa with onion"),
 ("Pesarattu with Upma",99,"v","Dosa","dosa",430,18,63,11,"d","f","Whole moong dosa stuffed with upma"),
 ("Ven Pongal",75,"v","Breakfast","rice",420,12,60,14,"e","f","Rice and moong dal with pepper and ghee"),
 ("Curd Rice",70,"v","Rice","rice",320,9,50,9,"d","l","Tempered curd rice with pomegranate"),
 ("Bisi Bele Bath",90,"v","Rice","rice",430,13,68,12,"d","fs*","Lentil, rice and vegetables with boondi"),
 ("Filter Coffee",30,"v","Beverages","cup",90,3,12,3,"e","b*","Fresh decoction, frothed milk"),
 ("Buttermilk",25,"v","Beverages","glass",45,2,5,2,"e","bl","Spiced, chilled"),
],
"r2":[
 ("Everyday Veg Thali",139,"v","Thali","thali",690,22,104,20,"d","f*","Dal, seasonal sabzi, 3 rotis, rice, curd"),
 ("Protein Dabba",169,"v","Thali","thali",640,34,78,20,"d","f*","Soya bhurji, dal, 3 rotis, sprouts, curd"),
 ("Rajma Chawal",119,"v","Rice Bowls","curry",560,19,92,12,"d","f*","Slow-cooked rajma over jeera rice"),
 ("Kadhi Pakora Rice",115,"v","Rice Bowls","curry",590,16,88,18,"e","f","Yoghurt kadhi with onion pakoras"),
 ("Paneer Bhurji Roti",155,"v","Mains","curry",580,28,54,27,"d","f","Paneer scramble with 3 rotis"),
 ("Dal Khichdi",105,"v","Rice Bowls","rice",470,17,76,11,"d","fl","Comfort khichdi with ghee and pickle"),
 ("Extra Roti (2)",24,"v","Sides","paratha",160,5,32,1,"e","","Whole wheat rotis"),
 ("Sweet Lassi",49,"v","Beverages","glass",210,7,32,6,"e","b","Thick, lightly sweet"),
 ("Masala Chaas",29,"v","Beverages","glass",50,3,5,2,"e","bl","Buttermilk with roasted cumin"),
],
"r3":[
 ("Chicken Dum Biryani",219,"n","Biryani","biryani",780,38,92,27,"e","fs*","Long-grain rice, on-the-bone chicken"),
 ("Student Chicken Biryani",149,"n","Biryani","biryani",560,27,68,19,"e","fs*","Single-serve portion with raita"),
 ("Veg Dum Biryani",169,"v","Biryani","biryani",620,14,96,19,"e","fs","Vegetables and saffron rice"),
 ("Egg Biryani",159,"e","Biryani","biryani",640,22,88,21,"e","fs","Two eggs, fried onion"),
 ("Paneer Biryani",199,"v","Biryani","biryani",700,24,90,25,"e","fs","Marinated paneer, mint"),
 ("Family Chicken Biryani",449,"n","Biryani","biryani",None,None,None,None,"-","fs3","Serves three, with raita and salan"),
 ("Chicken 65",179,"n","Starters","kebab",420,32,18,25,"e","s","Fried chicken, curry leaf"),
 ("Raita",35,"v","Sides","glass",70,3,7,3,"e","l","Onion and cucumber"),
 ("Chilled Cola 250 ml",40,"v","Beverages","glass",105,0,27,0,"d","b","Chilled cola"),
],
"r4":[
 ("Paneer Tikka Roll",129,"v","Rolls","roll",480,20,52,21,"e","fs*","Charred paneer, mint chutney"),
 ("Egg Roll",79,"e","Rolls","roll",390,14,44,17,"e","f*","Kolkata-style, two eggs"),
 ("Double Egg Chicken Roll",149,"n","Rolls","roll",590,34,50,27,"e","f*","Chicken tikka with two eggs"),
 ("Aloo Chatpata Roll",75,"v","Rolls","roll",430,9,64,15,"e","fs","Spiced potato, lime onion"),
 ("Soya Chaap Roll",119,"v","Rolls","roll",450,26,50,16,"e","fs","High-protein soya chaap"),
 ("Peri Peri Fries",85,"v","Sides","fries",380,5,48,19,"e","s","Crisp fries, peri peri"),
 ("Masala Lemonade",45,"v","Beverages","glass",80,0,20,0,"e","b","Fresh lime, black salt"),
 ("Cold Coffee",69,"v","Beverages","cup",220,7,32,7,"e","b*","Blended, not too sweet"),
],
"r5":[
 ("Grilled Chicken Power Bowl",249,"n","Bowls","bowl",520,46,48,15,"d","f*","180 g chicken, brown rice, greens"),
 ("Paneer Quinoa Bowl",239,"v","Bowls","bowl",540,31,46,25,"d","f*","Grilled paneer, quinoa, beans"),
 ("Tofu Peanut Bowl",219,"v","Bowls","bowl",490,29,50,19,"d","f","Tofu, soba, peanut dressing"),
 ("Chickpea Crunch Salad",149,"v","Salads","salad",330,15,42,11,"d","l","Chickpeas, cucumber, lemon tahini"),
 ("Sprouts Chaat Bowl",119,"v","Salads","salad",260,16,38,5,"d","l*","Sprouted moong, tomato, lime"),
 ("Egg White Bhurji Toast",139,"e","Light Meals","toast",290,24,30,7,"d","l","Five egg whites, multigrain toast"),
 ("Whey Banana Shake",129,"v","Beverages","glass",280,27,34,4,"d","b","24 g whey, banana, skim milk"),
 ("Unsweetened Iced Tea",59,"v","Beverages","glass",5,0,1,0,"d","bl","Cold brewed, lemon"),
],
"r6":[
 ("Veg Hakka Noodles",119,"v","Noodles","noodles",510,12,78,16,"e","f*","Wok-tossed vegetables"),
 ("Chicken Hakka Noodles",149,"n","Noodles","noodles",580,28,74,18,"e","f*","Wok-tossed chicken"),
 ("Chilli Paneer Rice Combo",169,"v","Combos","curry",690,23,92,25,"e","fs*","Chilli paneer over fried rice"),
 ("Schezwan Fried Rice",129,"v","Rice","rice",560,11,88,18,"e","fs","House schezwan"),
 ("Steamed Veg Momos",89,"v","Momos","momo",280,9,46,6,"e","l*","Eight pieces, red chutney"),
 ("Chicken Momos",109,"n","Momos","momo",330,20,42,9,"e","l*","Eight pieces, red chutney"),
 ("Hot & Sour Soup",79,"v","Soups","bowl",120,4,18,3,"e","sl","Pepper, vinegar, tofu"),
 ("Iced Lemon Tea",49,"v","Beverages","glass",95,0,24,0,"e","b","House brewed"),
],
"r7":[
 ("Aloo Paratha with Curd",79,"v","Parathas","paratha",480,13,68,17,"d","f*","Two stuffed parathas, curd, pickle"),
 ("Paneer Paratha with Curd",109,"v","Parathas","paratha",560,25,62,23,"d","f*","Two paneer parathas, curd, pickle"),
 ("Gobi Paratha with Curd",85,"v","Parathas","paratha",450,13,64,15,"d","f","Two cauliflower parathas"),
 ("Sattu Paratha Plate",89,"v","Parathas","paratha",520,21,74,15,"d","f","Roasted gram, chokha"),
 ("Poha",45,"v","Breakfast","rice",280,6,48,7,"d","l*","Peanuts, curry leaf, sev"),
 ("Moong Dal Cheela",75,"v","Breakfast","dosa",310,18,38,9,"d","l","Two cheelas, green chutney"),
 ("Adrak Chai",20,"v","Beverages","cup",80,2,12,2,"e","b*","Ginger tea"),
 ("Salted Lassi",45,"v","Beverages","glass",140,7,12,6,"e","b","Chilled"),
],
"r8":[
 ("Margherita 8 inch",179,"v","Pizza","pizza",720,28,92,26,"e","f*","Mozzarella, basil, tomato"),
 ("Farmhouse 8 inch",229,"v","Pizza","pizza",790,29,98,30,"e","f*","Onion, capsicum, corn, mushroom"),
 ("Chicken Pepperoni 8 inch",279,"n","Pizza","pizza",880,41,94,37,"e","f","Chicken pepperoni"),
 ("Large Veg Party Pizza",459,"v","Pizza","pizza",None,None,None,None,"-","f3","12 inch, serves three"),
 ("Garlic Bread",99,"v","Sides","toast",340,9,44,14,"e","","Four pieces, dip"),
 ("Creamy Pasta",169,"v","Pasta","noodles",610,17,74,27,"e","f","Penne, mushroom, cream"),
 ("Peach Iced Tea",69,"v","Beverages","glass",110,0,28,0,"e","b","Chilled"),
],
"r9":[
 ("Crispy Veg Burger",89,"v","Burgers","burger",430,11,58,17,"e","f*","Vegetable patty, house mayo"),
 ("Paneer Stack Burger",139,"v","Burgers","burger",560,22,56,28,"e","f","Crumbed paneer slab"),
 ("Classic Chicken Burger",129,"n","Burgers","burger",510,27,48,23,"e","f*","Grilled chicken, lettuce"),
 ("Veg Burger Meal",159,"v","Meals","burger",840,16,118,32,"e","f*","Burger, fries and cola"),
 ("Chicken Burger Meal",199,"n","Meals","burger",920,32,108,38,"e","f","Burger, fries and cola"),
 ("Fries",75,"v","Sides","fries",340,4,44,17,"e","","Salted"),
 ("Chocolate Shake",99,"v","Beverages","glass",390,9,56,14,"e","b","Thick shake"),
],
"r10":[
 ("Andhra Veg Meals",129,"v","Meals","thali",720,19,118,18,"e","fs*","Unlimited-style plate: rice, pappu, curry, rasam"),
 ("Chicken Curry Meals",189,"n","Meals","thali",860,40,112,26,"e","fs*","Rice, chicken curry, rasam, curd"),
 ("Egg Curry Rice",129,"e","Rice Bowls","curry",590,22,82,18,"e","fs","Two eggs in Andhra gravy"),
 ("Pappu Rice Bowl",95,"v","Rice Bowls","rice",480,17,80,10,"e","f*","Tomato dal, ghee, rice"),
 ("Gongura Paneer Bowl",159,"v","Rice Bowls","curry",620,24,78,24,"e","fs","Sorrel leaves, paneer"),
 ("Lemon Rice",79,"v","Rice Bowls","rice",410,8,68,12,"e","","Peanuts, turmeric"),
 ("Rasam",35,"v","Sides","bowl",60,2,10,1,"e","sl","Pepper-tomato"),
 ("Nannari Sherbet",35,"v","Beverages","glass",90,0,23,0,"e","b","Traditional cooler"),
],
"r11":[
 ("Bun Maska",45,"v","Snacks","toast",290,6,40,12,"e","*","Soft bun, salted butter"),
 ("Masala Noodles Bowl",59,"v","Snacks","noodles",390,9,54,15,"e","*","Vegetables, extra masala"),
 ("Cheesy Masala Noodles",79,"v","Snacks","noodles",470,14,55,22,"e","*","Double cheese"),
 ("Samosa (2)",40,"v","Snacks","samosa",310,5,38,16,"e","s*","Green chutney"),
 ("Grilled Veg Sandwich",79,"v","Snacks","toast",350,11,48,12,"e","l","Mint chutney, cheese"),
 ("Cutting Chai",20,"v","Beverages","cup",70,2,10,2,"e","b*","Strong and small"),
 ("Cold Coffee",65,"v","Beverages","cup",210,7,30,7,"e","b*","Classic, blended"),
 ("Hot Chocolate",89,"v","Beverages","cup",260,8,36,10,"e","b","Dark cocoa"),
],
"r12":[
 ("Seekh Kebab Plate",229,"n","Kebabs","kebab",520,38,12,35,"e","s*","Six pieces, rumali roti"),
 ("Afghani Chicken",259,"n","Kebabs","kebab",560,48,8,37,"e","*","Cream marinade"),
],
"r13":[
 ("Chole Kulche",119,"v","Mains","curry",640,20,96,20,"e","fs*","Two kulchas, pindi chole"),
 ("Dal Makhani Rice",139,"v","Rice Bowls","curry",660,20,90,24,"e","f*","Overnight dal, jeera rice"),
 ("Butter Chicken Rice",199,"n","Rice Bowls","curry",780,38,84,32,"e","f*","Tomato-cream gravy"),
 ("Paneer Butter Masala Combo",179,"v","Combos","curry",740,26,82,34,"e","f","With 3 rotis"),
 ("Tandoori Roti (2)",30,"v","Sides","paratha",190,6,38,1,"e","","Whole wheat"),
 ("Sweet Lassi",55,"v","Beverages","glass",220,7,34,6,"e","b","Malai top"),
],
"r14":[
 ("Gulab Jamun (2)",55,"v","Indian","dessert",300,4,48,10,"e","d*","Warm, cardamom syrup"),
 ("Choco Lava Cake",89,"v","Cakes","dessert",380,5,48,19,"e","d*","Molten centre"),
 ("Death by Brownie",119,"v","Cakes","dessert",460,6,58,23,"e","dx","Walnut brownie, fudge"),
 ("Mango Kulfi",49,"v","Ice Cream","dessert",190,4,24,9,"e","d","Stick kulfi"),
 ("Belgian Chocolate Scoop",79,"v","Ice Cream","dessert",230,4,26,12,"d","d*","Two scoops"),
],
}

# offers: code, label, percent, cap, minimum item total, free delivery?
OFFERS = {
 "r1":[("TIFFIN20","20% off up to ₹40 above ₹99",20,40,99,0)],
 "r2":[("DABBA25","25% off up to ₹50 above ₹129",25,50,129,0)],
 "r4":[("ROLLIN","15% off up to ₹45 above ₹149",15,45,149,0)],
 "r6":[("WOK30","30% off up to ₹60 above ₹199",30,60,199,0)],
 "r7":[("FREEDEL","Free delivery above ₹75",0,0,75,1)],
 "r8":[("SLICE20","20% off up to ₹80 above ₹249",20,80,249,0)],
 "r9":[("STACK15","15% off up to ₹50 above ₹149",15,50,149,0)],
 "r10":[("FREEDEL","Free delivery above ₹89",0,0,89,1)],
 "r11":[("FREEDEL","Free delivery above ₹59",0,0,59,1)],
 "r3":[("DUM15","15% off up to ₹75 above ₹299",15,75,299,0)],
}

OPTIONS = {  # (restaurant, item name): option groups; price is added to the base price
 ("r1","Masala Dosa"):[("Style","one",[("Classic",0),("Ghee roast",15)]),("Add-ons","many",[("Extra chutney",10),("Vada (1)",25)])],
 ("r2","Everyday Veg Thali"):[("Bread","one",[("3 rotis",0),("2 rotis + extra rice",0),("4 rotis",12)]),("Add-ons","many",[("Extra curd",15),("Papad",10)])],
 ("r2","Protein Dabba"):[("Add-ons","many",[("Extra soya bhurji",35),("Extra curd",15)])],
 ("r3","Chicken Dum Biryani"):[("Spice","one",[("Regular",0),("Extra spicy",0)]),("Add-ons","many",[("Boiled egg",15),("Extra raita",20)])],
 ("r4","Paneer Tikka Roll"):[("Wrap","one",[("Laccha paratha",0),("Whole wheat",10)]),("Add-ons","many",[("Extra paneer",35),("Cheese",20)])],
 ("r5","Paneer Quinoa Bowl"):[("Dressing","one",[("Lemon herb",0),("Peanut",0)]),("Add-ons","many",[("Extra paneer",45),("Boiled chickpeas",25)])],
 ("r5","Grilled Chicken Power Bowl"):[("Add-ons","many",[("Extra chicken 80 g",60),("Boiled egg",20)])],
 ("r8","Margherita 8 inch"):[("Crust","one",[("Classic",0),("Thin",0),("Cheese burst",60)])],
 ("r9","Crispy Veg Burger"):[("Add-ons","many",[("Cheese slice",15),("Extra patty",40)])],
}

DIET = {"v":"veg","n":"nonveg","e":"egg"}

def _build():
    rs, items = {}, {}
    for (i,name,cui,area,lat,lng,rt,n,c2,prep,pv,op,pas,art) in ORS:
        rs[i] = dict(id=i,name=name,cuisines=cui,area=area,lat=lat,lng=lng,rating=rt,ratings=n,
                     cost_for_two=c2,prep=prep,pure_veg=bool(pv),open=bool(op),pass_ok=bool(pas),art=art,
                     opens_at=None if op else "6:30 PM",
                     offers=[dict(code=a,label=b,pct=p,cap=c,min=m,free_delivery=bool(f)) for a,b,p,c,m,f in OFFERS.get(i,[])])
        for k,row in enumerate(M[i]):
            nm,pr,d,cat,a,kc,pt,cb,ft,src,tg,desc = row
            iid = f"{i}-{k+1}"
            nut = None if src=="-" else dict(kcal=kc,protein=pt,carbs=cb,fat=ft,src={"d":"declared","e":"estimate"}[src])
            opts=[dict(name=g,type=t,choices=[dict(name=c,price=p) for c,p in ch]) for g,t,ch in OPTIONS.get((i,nm),[])]
            items[iid]=dict(id=iid,rid=i,name=nm,price=pr,diet=DIET[d],category=cat,art=a,nutrition=nut,desc=desc,
                filling="f" in tg,spicy="s" in tg,light="l" in tg,beverage="b" in tg,dessert="d" in tg,
                popular="*" in tg,in_stock="x" not in tg,serves=next((int(c) for c in tg if c.isdigit()),1),
                side=cat=="Sides",options=opts)
    return rs, items

RESTAURANTS, ITEMS = _build()

# Instamart: name, pack, mrp, price, category, art, diet, tags
_IM = [
 ("Toned Milk","500 ml",28,27,"Dairy & Eggs","carton","v",""),("Farm Eggs","6 pcs",60,54,"Dairy & Eggs","eggs","e",""),
 ("Greek Yoghurt, Plain","100 g",50,45,"Dairy & Eggs","tub","v","protein"),("Paneer","200 g",95,89,"Dairy & Eggs","tub","v","protein"),
 ("Salted Butter","100 g",62,60,"Dairy & Eggs","tub","v",""),("Brown Bread","400 g",50,45,"Bread & Breakfast","bread","v",""),
 ("Peanut Butter, Crunchy","340 g",189,159,"Bread & Breakfast","jar","v","protein"),("Rolled Oats","1 kg",199,165,"Bread & Breakfast","pack","v",""),
 ("Bananas","6 pcs",48,39,"Fruit & Veg","banana","v",""),("Apples","4 pcs",140,119,"Fruit & Veg","apple","v",""),
 ("Onions","1 kg",45,36,"Fruit & Veg","veg","v",""),("Tomatoes","500 g",30,24,"Fruit & Veg","veg","v",""),
 ("Lemons","4 pcs",24,18,"Fruit & Veg","veg","v",""),("Salted Potato Chips","90 g",50,45,"Snacks","packet","v","snack"),
 ("Masala Peanuts","150 g",55,45,"Snacks","packet","v","snack"),("Roasted Makhana","70 g",99,79,"Snacks","packet","v","snack"),
 ("Roasted Chana","200 g",60,49,"Snacks","packet","v","snack protein"),("Digestive Biscuits","250 g",60,52,"Snacks","packet","v","snack"),
 ("Dark Chocolate","55 g",85,75,"Snacks","bar","v","snack sweet"),("Protein Bar, Cocoa","60 g",120,99,"Snacks","bar","v","snack protein"),
 ("Instant Noodles","4 pack",60,56,"Instant Food","packet","v",""),("Cup Noodles","70 g",50,45,"Instant Food","cup","v",""),
 ("Ready Poha","80 g",45,40,"Instant Food","cup","v",""),("Cola Can","300 ml",40,38,"Beverages","can","v","drink"),
 ("Sparkling Water","500 ml",60,50,"Beverages","bottle","v","drink"),("Coconut Water","200 ml",50,45,"Beverages","carton","v","drink"),
 ("Cold Coffee Bottle","200 ml",45,40,"Beverages","bottle","v","drink"),("Mango Drink","600 ml",45,40,"Beverages","bottle","v","drink"),
 ("Buttermilk","200 ml",15,14,"Beverages","carton","v","drink"),("Drinking Water","1 L",20,20,"Beverages","bottle","v","drink"),
 ("Vanilla Ice Cream Cup","100 ml",35,35,"Ice Cream","tub","v","sweet"),("Chocolate Cone","110 ml",60,55,"Ice Cream","cone","v","sweet"),
 ("Dishwash Liquid","250 ml",60,52,"Room Essentials","bottle","v",""),("Detergent Pods","10 pcs",199,169,"Room Essentials","pack","v",""),
 ("Tissue Roll","2 pack",90,75,"Room Essentials","roll2","v",""),("Toothpaste","150 g",110,95,"Room Essentials","pack","v",""),
 ("A4 Notebook","180 pages",80,68,"Stationery","book","v",""),("Gel Pens","5 pack",50,45,"Stationery","pen","v",""),
 ("Electrolyte Sachets","5 pack",105,95,"Wellness","pack","v",""),
]
IM = {}
for k,(n,q,mrp,p,c,a,d,t) in enumerate(_IM):
    IM[f"im{k+1}"]=dict(id=f"im{k+1}",name=n,pack=q,mrp=mrp,price=p,category=c,art=a,diet=DIET[d],tags=t.split(),in_stock=n!="Mango Drink")

CUISINES = sorted({c for r in RESTAURANTS.values() for c in r["cuisines"]})
