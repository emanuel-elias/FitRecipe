"""Títulos de receita do inglês para o português, por gramática: o inglês empilha palavras ("Lemon Chicken Soup") e os tradutores se perdem.

Só traduz quando conhece todas as palavras; senão devolve None e o título segue para o tradutor automático."""
import re

# palavra=tradução.gênero ; "_" é espaço. m/f e p de plural.
INGREDIENTS = """shells=massa_conchinha.f shell=concha.f pasta_shells=massa_conchinha.f chile=pimenta.f chiles=pimentas.fp chilies=pimentas.fp chilli=pimenta.f chillies=pimentas.fp linguini=linguine.m fusilli=fusilli.m rotini=macarrão_parafuso.m fettuccini=fettuccine.m fettucine=fettuccine.m orecchiette=orecchiette.m vermicelli=vermicelli.m mostaccioli=mostaccioli.m capellini=cabelo_de_anjo.m tagliatelle=tagliatelle.m pappardelle=pappardelle.m
orange_roughy=peixe_olho-de-vidro.m grouper=garoupa.m whitefish=peixe_branco.m white_fish=peixe_branco.m ahi=atum.m ahi_tuna=atum.m perch=perca.f bratwurst=salsicha_alemã.f andouille=linguiça_andouille.f andouille_sausage=linguiça_andouille.f salami=salame.m pastrami=pastrami.m mutton=carneiro.m game=caça.f smoked_salmon=salmão_defumado.m
jicama=jicama.f tomatillo=tomatillo.m tomatillos=tomatillos.mp sweetcorn=milho-verde.m fava_bean=fava.f fava_beans=favas.fp broad_bean=fava.f broad_beans=favas.fp string_beans=vagem.f string_bean=vagem.f escarole=escarola.f radicchio=radicchio.m rocket=rúcula.f capsicum=pimentão.m capsicums=pimentões.mp broccoli_rabe=brócolis_rabe.mp broccoli_raab=brócolis_rabe.mp kumara=batata-doce.f vidalia=cebola_doce.f vidalia_onion=cebola_doce.f napa_cabbage=acelga.f chinese_cabbage=acelga.f shiitakes=shiitakes.mp wild_mushroom=cogumelos_silvestres.mp wild_mushrooms=cogumelos_silvestres.mp mung_bean=feijão-mungo.m mung_beans=feijão-mungo.m hominy=canjica.f grits=canjiquinha.f kasha=trigo-sarraceno.m wheat_germ=gérmen_de_trigo.m cracked_wheat=triguilho.m wheat_berry=trigo_em_grão.m wheat_berries=trigo_em_grão.m multigrain=multigrãos.mp cellophane_noodles=macarrão_de_vidro.m glass_noodles=macarrão_de_vidro.m cellophane_noodle=macarrão_de_vidro.m
nectarine=nectarina.f tangerine=tangerina.f clementine=tangerina.f lychee=lichia.f guava=goiaba.f passion_fruit=maracujá.m gouda=queijo_gouda.m camembert=camembert.m stilton=queijo_stilton.m mascarpone=mascarpone.m pecorino=pecorino.m fontina=queijo_fontina.m havarti=queijo_havarti.m kalamata=azeitona_kalamata.f kalamata_olives=azeitonas_kalamata.fp salt=sal.m sea_salt=sal_marinho.m salt_and_pepper=sal_e_pimenta.m caraway=alcaravia.f caraway_seed=alcaravia.f peppercorn=grãos_de_pimenta.mp peppercorns=grãos_de_pimenta.mp port=vinho_do_porto.m madeira=vinho_madeira.m vermouth=vermute.m merlot=vinho_merlot.m cider=sidra.f marmalade=geleia_de_laranja.f orange_marmalade=geleia_de_laranja.f tapenade=tapenade.f gremolata=gremolata.f remoulade=molho_remoulade.m ponzu=molho_ponzu.m mojo=mojo.m puff_pastry=massa_folhada.f phyllo=massa_filo.f filo=massa_filo.f baguette=baguete.f naan=naan.m croutons=croutons.mp cornflake=flocos_de_milho.mp caviar=caviar.m pickle=picles.m pickles=picles.m
wild_salmon=salmão_selvagem.m chicken_broth=caldo_de_frango.m beet_greens=folhas_de_beterraba.fp grape_tomato=tomate-uva.m grape_tomatoes=tomates-uva.mp roma_tomatoes=tomates_italianos.mp green_tomatoes=tomates_verdes.mp green_tomato=tomate_verde.m portabellas=cogumelos_portobello.mp yogurt_cheese=coalhada_seca.f water_chestnut=castanha-d'água.f water_chestnuts=castanhas-d'água.fp cream_of_mushroom=creme_de_cogumelos.m
chicken=frango.m hen=galinha.f hens=galinhas.fp turkey=peru.m duck=pato.m beef=carne_bovina.f steak=bife.m steaks=bifes.mp pork=porco.m ham=presunto.m bacon=bacon.m lamb=cordeiro.m veal=vitela.f
venison=carne_de_veado.f goat=cabrito.m rabbit=coelho.m bison=bisão.m sausage=linguiça.f sausages=linguiças.fp chorizo=chorizo.m kielbasa=linguiça_polonesa.f prosciutto=presunto_cru.m pancetta=pancetta.f pepperoni=pepperoni.m
meat=carne.f meats=carnes.fp ground_beef=carne_moída.f ground_turkey=peru_moído.m ground_chicken=frango_moído.m ground_pork=carne_de_porco_moída.f corned_beef=carne_curada.f pulled_pork=porco_desfiado.m hamburger=hambúrguer.m
fish=peixe.m salmon=salmão.m tuna=atum.m cod=bacalhau_fresco.m tilapia=tilápia.f halibut=halibute.m catfish=bagre.m trout=truta.f snapper=pargo.m red_snapper=pargo.m haddock=hadoque.m swordfish=peixe-espada.m sole=linguado.m flounder=linguado.m
mahi_mahi=dourado.m sea_bass=robalo.m bass=robalo.m sardine=sardinha.f sardines=sardinhas.fp anchovy=anchova.f anchovies=anchovas.fp mackerel=cavala.f herring=arenque.m shrimp=camarão.m shrimps=camarões.mp prawn=camarão.m prawns=camarões.mp
crab=caranguejo.m crabmeat=carne_de_caranguejo.f lobster=lagosta.f scallop=vieira.f scallops=vieiras.fp clam=vôngole.m clams=vôngoles.mp mussel=mexilhão.m mussels=mexilhões.mp oyster=ostra.f oysters=ostras.fp seafood=frutos_do_mar.mp squid=lula.f
calamari=lula.f octopus=polvo.m crawfish=lagostim.m egg=ovo.m eggs=ovos.mp egg_white=clara_de_ovo.f egg_whites=claras_de_ovo.fp tofu=tofu.m tempeh=tempeh.m seitan=seitan.m edamame=edamame.m soy=soja.f
rice=arroz.m brown_rice=arroz_integral.m wild_rice=arroz_selvagem.m white_rice=arroz_branco.m jasmine_rice=arroz_de_jasmim.m basmati_rice=arroz_basmati.m sticky_rice=arroz_glutinoso.m rice_noodles=macarrão_de_arroz.m rice_noodle=macarrão_de_arroz.m
pasta=massa.f spaghetti=espaguete.m penne=penne.m linguine=linguine.m fettuccine=fettuccine.m orzo=orzo.m macaroni=macarrão.m noodle=macarrão.m noodles=macarrão.m egg_noodles=macarrão_com_ovos.m soba_noodles=macarrão_soba.m udon_noodles=macarrão_udon.m ramen_noodles=macarrão_lámen.m
tortellini=tortellini.m ravioli=ravióli.m rigatoni=rigatoni.m ziti=ziti.m farfalle=farfalle.m bow_tie_pasta=massa_gravatinha.f angel_hair_pasta=massa_cabelo_de_anjo.f angel_hair=cabelo_de_anjo.m gnocchi=nhoque.m
couscous=cuscuz.m quinoa=quinoa.f barley=cevada.f bulgur=triguilho.m millet=painço.m polenta=polenta.f oat=aveia.f oats=aveia.f wheat=trigo.m whole_wheat=trigo_integral.m whole_grain=grãos_integrais.mp buckwheat=trigo-sarraceno.m rye=centeio.m spelt=espelta.f flax=linhaça.f flaxseed=linhaça.f bran=farelo.m oat_bran=farelo_de_aveia.m wheat_bran=farelo_de_trigo.m cornmeal=fubá.m
potato=batata.f potatoes=batatas.fp sweet_potato=batata-doce.f sweet_potatoes=batatas-doces.fp yam=inhame.m yams=inhames.mp red_potatoes=batatas_vermelhas.fp red_potato=batata_vermelha.f new_potatoes=batatas_pequenas.fp new_potato=batata_pequena.f tomato=tomate.m tomatoes=tomates.mp cherry_tomatoes=tomates-cereja.mp cherry_tomato=tomate-cereja.m sun_dried_tomato=tomate_seco.m sun_dried_tomatoes=tomates_secos.mp
onion=cebola.f onions=cebolas.fp red_onion=cebola_roxa.f red_onions=cebolas_roxas.fp green_onion=cebolinha.f green_onions=cebolinhas.fp scallion=cebolinha.f scallions=cebolinhas.fp spring_onion=cebolinha.f shallot=chalota.f shallots=chalotas.fp leek=alho-poró.m leeks=alho-poró.m chive=cebolinha-francesa.f chives=cebolinha-francesa.f garlic=alho.m
pepper=pimenta.f peppers=pimentões.mp bell_pepper=pimentão.m bell_peppers=pimentões.mp red_pepper=pimentão_vermelho.m red_peppers=pimentões_vermelhos.mp red_bell_pepper=pimentão_vermelho.m green_pepper=pimentão_verde.m green_peppers=pimentões_verdes.mp black_pepper=pimenta-do-reino.f lemon_pepper=limão_e_pimenta.m chili_pepper=pimenta.f jalapeno=jalapeño.m jalapenos=jalapeños.mp poblano=pimenta_poblano.f green_chile=pimenta_verde.f green_chili=pimenta_verde.f green_chilies=pimentas_verdes.fp chipotle=pimenta_chipotle.f
carrot=cenoura.f carrots=cenouras.fp celery=salsão.m broccoli=brócolis.mp cauliflower=couve-flor.f cabbage=repolho.m red_cabbage=repolho_roxo.m brussels_sprouts=couve-de-bruxelas.f brussels_sprout=couve-de-bruxelas.f brussel_sprouts=couve-de-bruxelas.f kale=couve_kale.f collard_greens=couve.f collards=couve.f bok_choy=acelga_chinesa.f swiss_chard=acelga.f chard=acelga.f spinach=espinafre.m baby_spinach=espinafre_baby.m arugula=rúcula.f lettuce=alface.f romaine=alface-romana.f watercress=agrião.m endive=endívia.f greens=folhas_verdes.fp
mushroom=cogumelo.m mushrooms=cogumelos.mp portabella=cogumelo_portobello.m portobello=cogumelo_portobello.m portabella_mushrooms=cogumelos_portobello.mp portobello_mushrooms=cogumelos_portobello.mp portabella_mushroom=cogumelo_portobello.m portobello_mushroom=cogumelo_portobello.m shiitake=shiitake.m asparagus=aspargos.mp artichoke=alcachofra.f artichokes=alcachofras.fp zucchini=abobrinha.f courgette=abobrinha.f courgettes=abobrinhas.fp
squash=abóbora.f butternut_squash=abóbora-manteiga.f butternut=abóbora-manteiga.f acorn_squash=abóbora-bolota.f spaghetti_squash=abóbora-espaguete.f yellow_squash=abobrinha_amarela.f summer_squash=abobrinha.f winter_squash=abóbora.f pumpkin=abóbora.f eggplant=berinjela.f eggplants=berinjelas.fp aubergine=berinjela.f aubergines=berinjelas.fp cucumber=pepino.m cucumbers=pepinos.mp radish=rabanete.m radishes=rabanetes.mp beet=beterraba.f beets=beterrabas.fp beetroot=beterraba.f fennel=erva-doce.f okra=quiabo.m turnip=nabo.m turnips=nabos.mp parsnip=pastinaca.f parsnips=pastinacas.fp
corn=milho.m sweet_corn=milho-verde.m pea=ervilha.f peas=ervilhas.fp green_peas=ervilhas.fp split_pea=ervilha_partida.f split_peas=ervilhas_partidas.fp snow_peas=ervilhas-tortas.fp snow_pea=ervilha-torta.f sugar_snap_peas=ervilhas-tortas.fp snap_peas=ervilhas-tortas.fp black_eyed_peas=feijão-fradinho.m black_eyed_pea=feijão-fradinho.m
bean=feijão.m beans=feijão.m black_bean=feijão-preto.m black_beans=feijão-preto.m white_bean=feijão-branco.m white_beans=feijão-branco.m kidney_beans=feijão-vermelho.m kidney_bean=feijão-vermelho.m red_beans=feijão-vermelho.m red_bean=feijão-vermelho.m pinto_beans=feijão_carioca.m pinto_bean=feijão_carioca.m lima_beans=feijão-de-lima.m lima_bean=feijão-de-lima.m navy_bean=feijão-branco.m navy_beans=feijão-branco.m cannellini_beans=feijão-branco.m cannellini_bean=feijão-branco.m green_bean=vagem.f green_beans=vagem.f french_beans=vagem.f french_bean=vagem.f refried_beans=feijão_refrito.m garbanzo_bean=grão-de-bico.m garbanzo_beans=grão-de-bico.m garbanzo=grão-de-bico.m garbanzos=grão-de-bico.m chickpea=grão-de-bico.m chickpeas=grão-de-bico.m chick_pea=grão-de-bico.m chick_peas=grão-de-bico.m
lentil=lentilha.f lentils=lentilhas.fp red_lentil=lentilha_vermelha.f red_lentils=lentilhas_vermelhas.fp bean_sprouts=broto_de_feijão.m sprouts=brotos.mp vegetable=legumes.mp vegetables=legumes.mp veggie=legumes.mp veggies=legumes.mp root_vegetable=raízes.fp root_vegetables=raízes.fp sauerkraut=chucrute.m kimchi=kimchi.m
apple=maçã.f apples=maçãs.fp banana=banana.f bananas=bananas.fp orange=laranja.f oranges=laranjas.fp mandarin_orange=tangerina.f lemon=limão.m lemons=limões.mp lime=limão.m limes=limões.mp key_lime=limão.m citrus=frutas_cítricas.fp strawberry=morango.m strawberries=morangos.mp blueberry=mirtilo.m blueberries=mirtilos.mp raspberry=framboesa.f raspberries=framboesas.fp cranberry=cranberry.m cranberries=cranberries.mp blackberry=amora.f berry=frutas_vermelhas.fp berries=frutas_vermelhas.fp cherry=cereja.f cherries=cerejas.fp grape=uva.f grapes=uvas.fp peach=pêssego.m peaches=pêssegos.mp pear=pera.f pears=peras.fp plum=ameixa.f plums=ameixas.fp prune=ameixa_seca.f prunes=ameixas_secas.fp apricot=damasco.m apricots=damascos.mp mango=manga.f mangoes=mangas.fp pineapple=abacaxi.m papaya=mamão.m melon=melão.m cantaloupe=melão_cantaloupe.m watermelon=melancia.f kiwi=kiwi.m pomegranate=romã.f fig=figo.m figs=figos.mp date=tâmara.f dates=tâmaras.fp raisin=uva-passa.f raisins=uvas-passas.fp currant=groselha.f fruit=frutas.fp avocado=abacate.m avocados=abacates.mp olive=azeitona.f olives=azeitonas.fp black_olives=azeitonas_pretas.fp black_olive=azeitona_preta.f green_olives=azeitonas_verdes.fp green_olive=azeitona_verde.f caper=alcaparra.f capers=alcaparras.fp grapefruit=toranja.f rhubarb=ruibarbo.m coconut=coco.m tamarind=tamarindo.m
cheese=queijo.m cheddar=cheddar.m cheddar_cheese=queijo_cheddar.m parmesan=parmesão.m parmesan_cheese=queijo_parmesão.m feta=feta.m feta_cheese=queijo_feta.m mozzarella=muçarela.f mozzarella_cheese=muçarela.f ricotta=ricota.f ricotta_cheese=ricota.f cottage_cheese=queijo_cottage.m cream_cheese=cream_cheese.m goat_cheese=queijo_de_cabra.m blue_cheese=gorgonzola.m gorgonzola=gorgonzola.m gruyere=gruyère.m brie=brie.m provolone=provolone.m swiss_cheese=queijo_suíço.m asiago=queijo_asiago.m romano=queijo_romano.m halloumi=halloumi.m paneer=paneer.m pepper_jack=queijo_pepper_jack.m monterey_jack=queijo_monterey_jack.m
butter=manteiga.f brown_butter=manteiga_dourada.f milk=leite.m coconut_milk=leite_de_coco.m buttermilk=leitelho.m cream=creme.m sour_cream=creme_azedo.m yogurt=iogurte.m yoghurt=iogurte.m greek_yogurt=iogurte_grego.m kefir=kefir.m mayonnaise=maionese.f mayo=maionese.f mustard=mostarda.f dijon=mostarda_dijon.f dijon_mustard=mostarda_dijon.f honey_mustard=mostarda_e_mel.f ketchup=ketchup.m horseradish=raiz-forte.f wasabi=wasabi.m
honey=mel.m maple=xarope_de_bordo.m maple_syrup=xarope_de_bordo.m molasses=melaço.m brown_sugar=açúcar_mascavo.m sugar=açúcar.m caramel=caramelo.m chocolate=chocolate.m dark_chocolate=chocolate_amargo.m white_chocolate=chocolate_branco.m chocolate_chip=gotas_de_chocolate.fp cocoa=cacau.m coffee=café.m vanilla=baunilha.f mocha=moca.m matcha=matcha.m green_tea=chá-verde.m
peanut=amendoim.m peanuts=amendoim.m peanut_butter=pasta_de_amendoim.f almond=amêndoa.f almonds=amêndoas.fp almond_butter=pasta_de_amêndoa.f walnut=nozes.fp walnuts=nozes.fp pecan=noz-pecã.f pecans=nozes-pecãs.fp cashew=castanha-de-caju.f cashews=castanhas-de-caju.fp pistachio=pistache.m pistachios=pistaches.mp hazelnut=avelã.f hazelnuts=avelãs.fp pine_nut=pinoli.m pine_nuts=pinoli.m macadamia=macadâmia.f nut=nozes.fp nuts=nozes.fp chestnut=castanha_portuguesa.f chestnuts=castanhas_portuguesas.fp sesame=gergelim.m sesame_seed=gergelim.m sesame_seeds=gergelim.m sesame_oil=óleo_de_gergelim.m poppy_seed=papoula.f poppy_seeds=papoula.f sunflower_seed=sementes_de_girassol.fp chia=chia.f chia_seed=chia.f tahini=tahine.m
ginger=gengibre.m basil=manjericão.m thai_basil=manjericão_tailandês.m cilantro=coentro.m coriander=coentro.m parsley=salsinha.f rosemary=alecrim.m thyme=tomilho.m sage=sálvia.f oregano=orégano.m dill=endro.m mint=hortelã.f tarragon=estragão.m herb=ervas.fp herbs=ervas.fp lemongrass=capim-limão.m lavender=lavanda.f cumin=cominho.m paprika=páprica.f smoked_paprika=páprica_defumada.f cinnamon=canela.f nutmeg=noz-moscada.f saffron=açafrão.m turmeric=cúrcuma.f cardamom=cardamomo.m spice=especiarias.fp spices=especiarias.fp five_spice=cinco_especiarias.fp allspice=pimenta-da-jamaica.f sumac=sumagre.m
wine=vinho.m red_wine=vinho_tinto.m white_wine=vinho_branco.m beer=cerveja.f bourbon=bourbon.m tequila=tequila.f rum=rum.m sherry=xerez.m marsala=vinho_marsala.m vodka=vodca.f vinegar=vinagre.m balsamic_vinegar=vinagre_balsâmico.m apple_cider=sidra_de_maçã.f olive_oil=azeite.m miso=missô.m soy_sauce=molho_de_soja.m oyster_sauce=molho_de_ostra.m hoisin=molho_hoisin.m peanut_sauce=molho_de_amendoim.m hot_sauce=molho_de_pimenta.m sriracha=sriracha.f harissa=harissa.f
pesto=pesto.m salsa=salsa.f guacamole=guacamole.m hummus=homus.m tzatziki=tzatziki.m vinaigrette=vinagrete.m gravy=molho_de_carne.m chimichurri=chimichurri.m aioli=aïoli.m salsa_verde=salsa_verde.f protein=proteína.f whey=whey.m protein_powder=proteína_em_pó.f granola=granola.f sourdough=fermentação_natural.f breadcrumbs=farinha_de_rosca.f bread_crumbs=farinha_de_rosca.f panko=farinha_panko.f popcorn=pipoca.f
pita=pão_sírio.m tortilla=tortilha.f tortillas=tortilhas.fp corn_tortillas=tortilhas_de_milho.fp corn_tortilla=tortilha_de_milho.f flour_tortillas=tortilhas_de_trigo.fp"""

# Cabeças que pedem "de": sopa de, salada de.
DISHES = """rice_salad=salada_de_arroz.f tuna_salad=salada_de_atum.f chicken_salad=salada_de_frango.f egg_salad=salada_de_ovos.f green_salad=salada_verde.f picadillo=picadillo.m manicotti=manicotti.m blt=BLT.m tetrazzini=macarrão_de_forno_cremoso.m batter=massa_para_empanar.f reuben=sanduíche_Reuben.m cassoulet=cassoulet.m bundles=trouxinhas.fp parcels=trouxinhas.fp tapas=tapas.fp antipasto=antepasto.m onion_rings=anéis_de_cebola.mp rings=anéis.mp mole=mole_mexicano.m souvlaki=souvlaki.m succotash=refogado_de_milho_e_feijão.m jelly=geleia.f loaves=pães.mp puffs=bolinhos_folhados.mp sauerbraten=sauerbraten.m chimichangas=chimichangas.fp chimichanga=chimichanga.f albondigas=albôndegas.fp scaloppine=escalopes.mp scallopini=escalopes.mp bulgogi=bulgogi.m slices=fatias.fp meatloaves=bolos_de_carne.mp crostini=crostini.m saltimbocca=saltimbocca.m calzones=calzones.mp squares=quadradinhos.mp panzanella=panzanella.f dumpling=bolinho_cozido.m popovers=popovers.mp subs=sanduíches_no_pão_comprido.mp sub=sanduíche_no_pão_comprido.m fondue=fondue.m crackers=biscoitos_salgados.mp fattoush=fattoush.m cobbler=torta_rústica_de_frutas.f spaetzle=spätzle.m carnitas=carnitas.fp custard=creme_de_ovos.m pate=patê.m gyros=gyros.mp gyro=gyro.m crumble=crumble.m posole=pozole.m pozole=pozole.m gingerbread=pão_de_gengibre.m pretzels=pretzels.mp yakitori=yakitori.m shakshuka=shakshuka.f harira=harira.f platter=travessa.f dahl=dal.m colcannon=colcannon.m strudel=strudel.m kofta=kafta.f koftas=kaftas.fp gravlax=gravlax.m etouffee=étouffée.m fricassee=fricassê.m bobotie=bobotie.m patty=hambúrguer.m taquitos=taquitos.mp cioppino=cioppino.m tempura=tempurá.m chilaquiles=chilaquiles.mp congee=canja_de_arroz_chinesa.f rosti=batata_rösti.f hotdish=assado_de_forno.m hot_dish=assado_de_forno.m pierogi=pierogi.m pierogies=pierogi.m avgolemono=sopa_grega_de_limão_e_ovo.f roulade=rocambole.m roulades=rolinhos.mp tostada=tostada.f pulao=pulao.m torte=torta.f spanakopita=spanakopita.f caponata=caponata.f yakisoba=yakisoba.m sukiyaki=sukiyaki.m mulligatawny=sopa_mulligatawny.f mulligatawny_soup=sopa_mulligatawny.f rissoles=rissoles.mp turnovers=pastéis_de_forno.mp tonkatsu=tonkatsu.m bouillabaisse=bouillabaisse.f hoagies=sanduíches_no_pão_comprido.mp chalupas=chalupas.fp punch=ponche.m pot=ensopado.m stacks=torres.fp dessert=sobremesa.f popcorn_chicken=pipoca_de_frango.f cocktail=coquetel.m stromboli=stromboli.m kedgeree=kedgeree.m bibimbap=bibimbap.m larb=larb.m laksa=laksa.f baba_ganoush=babaganuche.m caprese_salad=salada_caprese.f caesar_salad=salada_caesar.f greek_salad=salada_grega.f cobb_salad=salada_cobb.f chef_salad=salada_do_chef.f noodle_soup=sopa_de_macarrão.f pea_soup=sopa_de_ervilha.f rice_pudding=arroz-doce.m bread_pudding=pudim_de_pão.m rice_bowl=tigela_de_arroz.f rice_bowls=tigelas_de_arroz.fp poke=poke.m
soup=sopa.f soups=sopas.fp stew=ensopado.m chowder=sopa_cremosa.f bisque=sopa_cremosa.f broth=caldo.m stock=caldo.m chili=chili.m gumbo=gumbo.m goulash=goulash.m salad=salada.f salads=saladas.fp slaw=salada_de_repolho.f coleslaw=salada_de_repolho.f potato_salad=salada_de_batata.f pasta_salad=salada_de_macarrão.f fruit_salad=salada_de_frutas.f
casserole=assado_de_forno.m bake=assado_de_forno.m gratin=gratinado.m lasagna=lasanha.f lasagne=lasanha.f enchilada=enchilada.f enchiladas=enchiladas.fp burrito=burrito.m burritos=burritos.mp taco=taco.m tacos=tacos.mp quesadilla=quesadilla.f quesadillas=quesadillas.fp fajita=fajita.f fajitas=fajitas.fp nachos=nachos.mp tamale=tamale.m tamales=tamales.mp tostadas=tostadas.fp flautas=flautas.fp empanadas=empanadas.fp wrap=wrap.m wraps=wraps.mp lettuce_wraps=trouxinhas_de_alface.fp sandwich=sanduíche.m sandwiches=sanduíches.mp panini=panini.m burger=hambúrguer.m burgers=hambúrgueres.mp hamburgers=hambúrgueres.mp cheeseburger=cheeseburger.m cheeseburgers=cheeseburgers.mp patties=hambúrgueres.mp sliders=mini-hambúrgueres.mp pizza=pizza.f pizzas=pizzas.fp calzone=calzone.m melt=sanduíche_quente_com_queijo.m melts=sanduíches_quentes_com_queijo.mp toast=torrada.f toasts=torradas.fp bruschetta=bruschetta.f hot_dogs=cachorros-quentes.mp hot_dog=cachorro-quente.m pitas=pães_sírios_recheados.mp
curry=curry.m curries=curries.mp stir_fry=refogado.m stirfry=refogado.m saute=refogado.m hash=picadinho.m skillet=frigideirada.f risotto=risoto.m pilaf=arroz_pilaf.m paella=paella.f jambalaya=jambalaya.f fried_rice=arroz_frito.m biryani=biryani.m dal=dal.m dhal=dal.m masala=masala.m korma=korma.m vindaloo=vindaloo.m tagine=tagine.m ragu=ragu.m ragout=ragu.m stroganoff=estrogonofe.m meatloaf=bolo_de_carne.m meatballs=almôndegas.fp meatball=almôndega.f pot_roast=carne_de_panela.f roast=assado.m pot_pie=torta_salgada.f pie=torta.f pies=tortas.fp quiche=quiche.f quiches=quiches.fp frittata=fritada.f frittatas=fritadas.fp omelet=omelete.f omelette=omelete.f omelets=omeletes.fp scramble=ovos_mexidos.mp scrambled_eggs=ovos_mexidos.mp poached_eggs=ovos_pochê.mp deviled_eggs=ovos_recheados.mp souffle=suflê.m strata=strata.f crepes=crepes.mp crepe=crepe.m
pancakes=panquecas.fp pancake=panqueca.f waffles=waffles.mp waffle=waffle.m french_toast=rabanada.f oatmeal=mingau_de_aveia.m porridge=mingau.m muesli=muesli.m cereal=cereal.m muffins=muffins.mp muffin=muffin.m scones=scones.mp biscuits=pãezinhos.mp rolls=rolinhos.mp roll=rolinho.m spring_rolls=rolinhos-primavera.mp spring_roll=rolinho-primavera.m summer_rolls=rolinhos_vietnamitas.mp egg_rolls=rolinhos-primavera.mp egg_roll=rolinho-primavera.m cabbage_rolls=charutinhos_de_repolho.mp buns=pãezinhos.mp bread=pão.m bread_roll=pãozinho.m breads=pães.mp flatbread=pão_achatado.m flatbreads=pães_achatados.mp cornbread=pão_de_milho.m corn_bread=pão_de_milho.m loaf=pão_de_forma.m bagels=bagels.mp bagel=bagel.m focaccia=focaccia.f pizza_dough=massa_de_pizza.f dough=massa.f
cake=bolo.m cakes=bolinhos.mp cupcakes=cupcakes.mp cheesecake=cheesecake.m brownies=brownies.mp cookies=biscoitos.mp cookie=biscoito.m bars=barrinhas.fp bar=barrinha.f balls=bolinhas.fp bites=bocadinhos.mp pudding=pudim.m mousse=musse.f parfait=parfait.m  smoothie=vitamina.f smoothies=vitaminas.fp shake=shake.m milkshake=milk-shake.m lemonade=limonada.f juice=suco.m tea=chá.m latte=latte.m popsicles=picolés.mp sorbet=sorbet.m ice_cream=sorvete.m
dip=pastinha.f spread=pasta.f dressing=molho.m salad_dressing=molho_para_salada.m sauce=molho.m sauces=molhos.mp pasta_sauce=molho_para_massa.m spaghetti_sauce=molho_de_tomate_para_espaguete.m tomato_sauce=molho_de_tomate.m cream_sauce=molho_cremoso.m cheese_sauce=molho_de_queijo.m marinara=molho_marinara.m marinara_sauce=molho_marinara.m marinade=marinada.f glaze=glacê.m relish=relish.m chutney=chutney.m jam=geleia.f raita=raita.f butter_sauce=molho_de_manteiga.m wine_sauce=molho_de_vinho.m meat_sauce=molho_de_carne.m sauce_with_meat=molho_com_carne.m compote=compota.f topping=cobertura.f filling=recheio.m stuffing=recheio.m rub=tempero_seco.m seasoning=tempero.m crust=massa.f syrup=calda.f
fritters=bolinhos.mp croquettes=croquetes.mp nuggets=nuggets.mp fingers=tirinhas.fp strips=tirinhas.fp sticks=palitos.mp chips=chips.mp crisps=chips.mp fries=batatas_fritas.fp french_fries=batatas_fritas.fp wedges=gomos.mp oven_fries=batatas_de_forno.fp hash_browns=batata_rösti.f kebabs=espetinhos.mp kebab=espetinho.m kabobs=espetinhos.mp kabob=espetinho.m skewers=espetinhos.mp satay=espetinhos_satay.mp dumplings=bolinhos_cozidos.mp potstickers=guioza.m wontons=wontons.mp wonton=wonton.m sushi=sushi.m bowl=tigela.f bowls=tigelas.fp packets=papelotes.mp pockets=pastéis.mp cups=copinhos.mp boats=barquinhos.mp rolls_ups=rolinhos.mp roll_ups=rolinhos.mp rollups=rolinhos.mp pinwheels=rolinhos_fatiados.mp pasta_bake=macarrão_de_forno.m pasta_sauce_with_meat=molho_de_carne.m medley=mistura.f mix=mistura.f trail_mix=mix_de_castanhas.m snack=lanche.m snacks=lanches.mp tart=torta.f tarts=tortinhas.fp puree=purê.m mash=purê.m kugel=kugel.m latkes=latkes.mp appetizer=entrada.f appetizers=entradas.fp dinner=jantar.m lunch=almoço.m supper=jantar.m meal=refeição.f breakfast=café_da_manhã.m ceviche=ceviche.m gazpacho=gaspacho.m ratatouille=ratatouille.m borscht=borscht.m minestrone=minestrone.m minestrone_soup=minestrone.m tabbouleh=tabule.m tabouli=tabule.m falafel=falafel.m falafels=falafels.mp moussaka=moussaka.f cacciatore=cacciatore.m schnitzel=schnitzel.m jerky=carne-seca.f
mac_cheese=macarrão_com_queijo.m mac_and_cheese=macarrão_com_queijo.m macaroni_and_cheese=macarrão_com_queijo.m sloppy_joes=sanduíches_de_carne_moída.mp sloppy_joe=sanduíche_de_carne_moída.m shepherds_pie=torta_de_carne_com_purê.f shepherd's_pie=torta_de_carne_com_purê.f cottage_pie=torta_de_carne_com_purê.f mashed_potatoes=purê_de_batata.m mashed_potato=purê_de_batata.m mashed_sweet_potatoes=purê_de_batata-doce.m mashed_cauliflower=purê_de_couve-flor.m baked_beans=feijão_assado.m lo_mein=lo_mein.m chow_mein=chow_mein.m pad_thai=pad_thai.m pho=pho.m applesauce=purê_de_maçã.m guacamole_dip=guacamole.m baked_ziti=ziti_de_forno.m chop_suey=chop_suey.m egg_foo_young=egg_foo_young.m overnight_oats=aveia_dormida.f"""

# Cortes: pedem "de" com o bicho colado e "com" para o resto.
CUTS = """breast=peito.m breasts=peitos.mp thigh=sobrecoxa.f thighs=sobrecoxas.fp drumsticks=coxas.fp legs=coxas.fp leg=pernil.m wings=asas.fp wing=asa.f tenderloin=filé-mignon.m tenderloins=filés-mignon.mp loin=lombo.m chop=costeleta.f chops=costeletas.fp ribs=costelinhas.fp shoulder=paleta.f shanks=canelas.fp fillet=filé.m fillets=filés.mp filet=filé.m filets=filés.mp tenders=filezinhos.mp cutlet=filé_fino.m cutlets=filés_finos.mp medallions=medalhões.mp roast=assado.m livers=fígados.mp liver=fígado.m brisket=peito_bovino.m steak=filé.m steaks=filés.mp hearts=corações.mp salad=salada.f"""
WHOLE = """flank_steak=fraldinha.f skirt_steak=fraldinha.f sirloin_steak=bife_de_alcatra.m sirloin=alcatra.f london_broil=bife_london_broil.m salisbury_steak=bife_salisbury.m beef_tenderloin=filé-mignon.m pork_tenderloin=filé-mignon_suíno.m pork_loin=lombo_de_porco.m pork_chops=costeletas_de_porco.fp pork_chop=costeleta_de_porco.f pork_roast=assado_de_porco.m beef_roast=carne_assada.f roast_beef=rosbife.m pork_ribs=costelinhas_de_porco.fp chicken_liver=fígado_de_frango.m cornish_hens=galetos.mp cornish_game_hens=galetos.mp game_hens=galetos.mp turkey_bacon=bacon_de_peru.m turkey_sausage=linguiça_de_peru.f chicken_sausage=linguiça_de_frango.f italian_sausage=linguiça_italiana.f artichoke_hearts=corações_de_alcachofra.mp artichoke_heart=coração_de_alcachofra.m sea_scallops=vieiras.fp tuna_steaks=filés_de_atum.mp tuna_steak=filé_de_atum.m salmon_steaks=postas_de_salmão.fp swordfish_steaks=postas_de_peixe-espada.fp stew_meat=carne_para_ensopado.f ground_meat=carne_moída.f"""

# Adjetivos no masculino singular. Flexionados por regra.
ADJECTIVES = """mixed=misto fast=rápido speedy=rápido easiest=fácil gingered=com_gengibre gingery=com_gengibre italiano=italiano peppered=com_pimenta polynesian=polinésio simply=simples brined=em_salmoura browned=dourado rich=encorpado fragrant=aromático aromatic=aromático homestyle=caseiro crusty=crocante wilted=murcho simmered=cozido minted=com_hortelã dilled=com_endro rotisserie=de_rotisseria western=do_oeste_dos_EUA bavarian=bávaro bistro=de_bistrô thick=grosso flavorful=saboroso smokey=defumado caramelised=caramelizado cambodian=cambojano taiwanese=taiwanês northern=do_norte carolina=da_Carolina buttered=com_manteiga szechwan=de_Sichuan roman=romano encrusted=em_crosta plain=simples preserved=em_conserva jumbo=grande drunken=bêbado rolled=enrolado deluxe=especial supreme=especial gourmet=gourmet microwaved=no_micro-ondas skewered=no_espeto canned=em_lata paleo=paleo lazy=de_preguiçoso fancy=caprichado velvety=aveludado silky=aveludado refreshing=refrescante sweetened=adoçado unsweetened=sem_açúcar multi_grain=multigrãos veggie_packed=com_muitos_legumes stir_fried=refogado stirfried=refogado crumbed=empanado pan_grilled=grelhado_na_frigideira char_grilled=grelhado_na_brasa fall_off_the_bone=desmanchando sri_lankan=do_Sri_Lanka pakistani=paquistanês bengali=bengali punjabi=punjabi saudi=saudita jewish=judaico jordanian=jordaniano palestinian=palestino kenyan=queniano ghanaian=ganês ecuadorian=equatoriano venezuelan=venezuelano bolivian=boliviano cypriot=cipriota albanian=albanês estonian=estoniano lithuanian=lituano latvian=letão slovak=eslovaco
easy=fácil quick=rápido simple=simples healthy=saudável healthier=mais_saudável creamy=cremoso spicy=picante zesty=saboroso hot=quente cold=frio warm=morno chilled=gelado tangy=ácido savory=salgado sweet=doce sour=azedo crispy=crocante crunchy=crocante crisp=crocante tender=macio juicy=suculento hearty=reforçado chunky=em_pedaços classic=clássico traditional=tradicional authentic=autêntico rustic=rústico light=leve lite=leve lighter=mais_leve delicious=delicioso tasty=gostoso yummy=gostoso savoury=salgado perfect=perfeito fresh=fresco homemade=caseiro basic=básico simple=simples colorful=colorido festive=festivo favorite=favorito favourite=favorito elegant=elegante special=especial vegetarian=vegetariano vegan=vegano meatless=sem_carne lean=magro skinny=leve fluffy=fofinho moist=úmido sticky=caramelizado smoky=defumado cheesy=com_queijo lemony=com_limão garlicky=com_alho nutty=com_nozes herby=com_ervas minty=com_hortelã peppery=apimentado fruity=com_frutas saucy=com_molho stacked=em_camadas boneless=sem_osso skinless=sem_pele raw=cru instant=instantâneo mini=mini crustless=sem_massa flourless=sem_farinha eggless=sem_ovo mild=suave fiery=picante piquant=picante
roasted=assado baked=assado grilled=grelhado fried=frito broiled=grelhado steamed=no_vapor boiled=cozido braised=braseado stewed=ensopado poached=pochê seared=selado smoked=defumado sauteed=refogado toasted=tostado charred=tostado blackened=em_crosta_de_especiarias barbecued=na_brasa marinated=marinado stuffed=recheado glazed=glaceado breaded=empanado battered=empanado crusted=em_crosta coated=empanado mashed=amassado smashed=amassado scalloped=gratinado creamed=ao_creme curried=ao_curry spiced=com_especiarias seasoned=temperado herbed=com_ervas caramelized=caramelizado shredded=desfiado pulled=desfiado ground=moído minced=moído sliced=fatiado chopped=picado diced=em_cubos layered=em_camadas pickled=em_conserva dried=seco frozen=congelado pan_fried=frito_na_frigideira pan_seared=selado_na_frigideira pan_roasted=assado_na_frigideira oven_roasted=assado_no_forno oven_baked=assado_no_forno oven_fried=empanado_de_forno deep_fried=frito slow_roasted=assado_lentamente twice_baked=assado_duas_vezes fire_roasted=assado_na_brasa honey_glazed=glaceado_com_mel beer_battered=empanado_na_cerveja rubbed=temperado scrambled=mexido candied=caramelizado dressed=temperado tossed=misturado cooked=cozido
chinese=chinês japanese=japonês thai=tailandês vietnamese=vietnamita korean=coreano indian=indiano indonesian=indonésio malaysian=malaio filipino=filipino asian=asiático oriental=oriental italian=italiano french=francês spanish=espanhol portuguese=português greek=grego turkish=turco moroccan=marroquino tunisian=tunisiano algerian=argelino egyptian=egípcio lebanese=libanês persian=persa israeli=israelense ethiopian=etíope african=africano west_african=da_África_Ocidental south_african=sul-africano nigerian=nigeriano mexican=mexicano cuban=cubano caribbean=caribenho jamaican=jamaicano puerto_rican=porto-riquenho brazilian=brasileiro argentinian=argentino argentine=argentino peruvian=peruano colombian=colombiano chilean=chileno german=alemão austrian=austríaco swiss=suíço belgian=belga dutch=holandês danish=dinamarquês swedish=sueco norwegian=norueguês finnish=finlandês icelandic=islandês scandinavian=escandinavo british=britânico english=inglês irish=irlandês scottish=escocês welsh=galês polish=polonês russian=russo ukrainian=ucraniano hungarian=húngaro romanian=romeno bulgarian=búlgaro czech=tcheco croatian=croata serbian=sérvio armenian=armênio georgian=georgiano sicilian=siciliano tuscan=toscano mediterranean=mediterrâneo middle_eastern=do_Oriente_Médio southern=do_sul_dos_EUA southwestern=do_sudoeste_dos_EUA southwest=do_sudoeste_dos_EUA american=americano canadian=canadense hawaiian=havaiano australian=australiano european=europeu tropical=tropical cajun=cajun creole=creole tex_mex=tex-mex latin=latino balinese=balinês szechuan=de_Sichuan sichuan=de_Sichuan cantonese=cantonês mongolian=mongol burmese=birmanês afghan=afegão iranian=iraniano iraqi=iraquiano syrian=sírio yemeni=iemenita catalan=catalão basque=basco singapore=de_Singapura santa_fe=de_Santa_Fé texas=do_Texas provencal=provençal
red=vermelho green=verde white=branco black=preto yellow=amarelo golden=dourado brown=dourado purple=roxo pink=rosado sweet_and_sour=agridoce sweet_sour=agridoce hot_and_sour=quente_e_ácido sweet_and_spicy=doce_e_picante sweet_spicy=doce_e_picante old_fashioned=à_moda_antiga whole=inteiro baby=mini double=duplo open_faced=aberto two_ingredient=com_dois_ingredientes high_protein=rico_em_proteína high_fiber=rico_em_fibras hard_boiled=cozido soft_boiled=de_gema_mole better=melhorado no_bake=sem_forno no_cook=sem_fogão
bbq=ao_barbecue barbecue=ao_barbecue teriyaki=teriyaki alfredo=ao_molho_alfredo buffalo=ao_molho_buffalo kung_pao=kung_pao tandoori=tandoori tikka=tikka jerk=jerk balsamic=ao_balsâmico primavera=primavera florentine=à_florentina parmigiana=à_parmegiana parmesan_crusted=em_crosta_de_parmesão marsala_style=ao_marsala piccata=ao_molho_piccata scampi=ao_alho_e_limão cordon_bleu=cordon_bleu fra_diavolo=ao_molho_picante carbonara=à_carbonara bolognese=à_bolonhesa puttanesca=à_puttanesca nicoise=niçoise caesar=caesar waldorf=Waldorf cobb=cobb caprese=caprese ranch=ao_molho_ranch general_tso's=general_tso mu_shu=moo_shu moo_shu=moo_shu adobo=adobo paprikash=ao_molho_de_páprica provencale=à_provençal milanese=à_milanesa"""

# Vão para o fim do título, na ordem.
ENDS = """california=da_Califórnia baja=da_Baja_Califórnia sunday=de_domingo picnic=de_piquenique potluck=de_festa for_two=para_dois for_one=para_um for_2=para_dois for_1=para_um for_a_crowd=para_muita_gente family=de_família company=para_visitas fiesta=de_festa dad's=do_papai dads=do_papai mama's=da_mamãe momma's=da_mamãe granny's=da_vovó nana's=da_vovó abm=na_máquina_de_pão foil=no_papel-alumínio grill=na_grelha dutch_oven=na_panela_de_ferro cast_iron=na_frigideira_de_ferro clay_pot=na_panela_de_barro wok=no_wok georgia=da_Geórgia florida=da_Flórida boston=de_Boston maryland=de_Maryland north_african=do_Norte_da_África low_gi=de_baixo_índice_glicêmico keto=cetogênico no_salt=sem_sal no_sugar=sem_açúcar no_fat=sem_gordura low_salt=com_pouco_sal extra_lean=muito_magro rice_cooker=na_panela_de_arroz dutch_baby=dutch_baby skillet=de_frigideira
crock_pot=na_panela_elétrica crockpot=na_panela_elétrica slow_cooker=na_panela_elétrica slow_cooked=de_cozimento_lento pressure_cooker=na_panela_de_pressão instant_pot=na_panela_de_pressão_elétrica microwave=no_micro-ondas bread_machine=na_máquina_de_pão stovetop=no_fogão air_fryer=na_air_fryer oven=de_forno one_pot=de_uma_panela_só one_pan=de_uma_panela_só one_dish=de_uma_travessa_só sheet_pan=de_assadeira campfire=de_acampamento weeknight=para_o_dia_a_dia summer=de_verão winter=de_inverno autumn=de_outono fall=de_outono spring=de_primavera holiday=de_festa thanksgiving=de_Ação_de_Graças christmas=de_Natal easter=de_Páscoa party=de_festa country=da_roça garden=da_horta harvest=da_colheita farmhouse=da_fazenda super_bowl=(Super_Bowl) breakfast=de_café_da_manhã brunch=de_brunch lunch=de_almoço
low_fat=com_pouca_gordura lowfat=com_pouca_gordura reduced_fat=com_menos_gordura fat_free=sem_gordura nonfat=sem_gordura low_carb=low_carb low_calorie=com_poucas_calorias low_cal=com_poucas_calorias low_sodium=com_pouco_sódio sugar_free=sem_açúcar gluten_free=sem_glúten wheat_free=sem_trigo dairy_free=sem_laticínios egg_free=sem_ovo oil_free=sem_óleo diabetic=para_diabéticos ww=(Vigilantes_do_Peso) weight_watchers=(Vigilantes_do_Peso) moms=da_mamãe mom's=da_mamãe my_mom's=da_minha_mãe grandma's=da_vovó grandmas=da_vovó my=da_casa my_favorite=favorito_da_casa everyday=do_dia_a_dia restaurant_style=à_moda_de_restaurante copycat=(imitação) leftover=de_sobras new_england=da_Nova_Inglaterra manhattan=de_Manhattan louisiana=da_Louisiana mardi_gras=de_Mardi_Gras new_orleans=de_Nova_Orleans philly=da_Filadélfia 30_minute=em_30_minutos 15_minute=em_15_minutos 20_minute=em_20_minutos 5_minute=em_5_minutos 10_minute=em_10_minutos"""
GLUE = {",": ",", "with": "com", "w": "com", "and": "e", "&": "e", "n": "e", "'n'": "e", "'n": "e", "n'": "e", "plus": "e", "in": "em", "on": "sobre", "over": "sobre", "without": "sem", "or": "ou", "for": "para", "topped": None}
FILLED = {"stuffed": "recheado com", "filled": "recheado com", "crusted": "em crosta de", "glazed": "glaceado com", "wrapped": "enrolado em", "topped": "coberto com", "rubbed": "temperado com", "marinated": "marinado em", "infused": "com",
          "roasted": "assado com", "baked": "assado com", "grilled": "grelhado com", "braised": "braseado com", "poached": "cozido em", "coated": "coberto com", "smothered": "coberto com", "spiked": "com", "scented": "aromatizado com", "flavored": "com sabor de"}
DROP = {"recipe", "style", "ever", "the", "a", "best", "great", "good", "awesome", "amazing", "ultimate", "super", "really", "very", "too", "famous", "real", "fabulous", "wonderful", "all", "excellent", "fantastic", "incredible", "scrumptious", "heavenly", "terrific", "sensational", "world's", "original", "another", "version", "luscious", "way", "almost", "oamc", "#rsc", "#5fix", "#sp5"}


COOKED = {"roasted", "baked", "grilled", "fried", "smoked", "toasted", "charred", "blackened", "shredded", "pulled", "ground", "minced", "sliced", "chopped", "dried", "fresh", "frozen", "caramelized", "poached", "steamed", "raw", "sauteed", "marinated",
          "pickled", "braised", "oven roasted", "fire roasted", "slow roasted", "candied", "red", "green", "white", "black", "yellow", "purple", "golden", "brown", "baby", "lean", "hard boiled", "broiled", "boiled", "curried", "spiced"}


MEATS = {"chicken", "turkey", "beef", "pork", "ham", "lamb", "salmon", "tuna", "cod", "tilapia", "halibut", "shrimp", "prawns", "fish", "scallops", "tofu", "duck", "trout", "steak", "crab"}


def _load(text, nouns=True):
    out = {}
    for item in text.split():
        k, v = item.split("=", 1)
        if nouns:
            v, g = v.rsplit(".", 1)
            v = (v.replace("_", " "), g)
        else:
            v = v.replace("_", " ")
        out[k.replace("_", " ")] = v
    return out


I, D, C, W = (_load(x) for x in (INGREDIENTS, DISHES, CUTS, WHOLE))
A, E = _load(ADJECTIVES, False), _load(ENDS, False)
PHRASES = {k for t in (I, D, W, A, E, C) for k in t}
PLACES = set(re.findall(r"(\S+)=", ADJECTIVES.split("\nchinese=")[1].split("\nred=")[0].replace("_", " "))) | {"chinese", "west african", "south african", "puerto rican", "middle eastern"}
IRREGULAR = {"alemão": "alemã alemães alemãs", "catalão": "catalã catalães catalãs", "europeu": "europeia europeus europeias", "cru": "crua crus cruas", "espanhol": "espanhola espanhóis espanholas", "mongol": "mongol mongóis mongóis",
             "fácil": "fácil fáceis fáceis", "saudável": "saudável saudáveis saudáveis", "simples": "simples simples simples"}
SAME = {"em", "ao", "à", "com", "sem", "de", "do", "da", "no", "na", "mini", "baby", "pochê", "cajun", "creole", "teriyaki", "tandoori", "tikka", "jerk", "caesar", "cobb", "kung", "primavera", "niçoise", "caprese", "adobo", "cordon", "general", "moo", "tex-mex", "Waldorf"}


def bend(adj, g):
    """'assado no forno', fp -> 'assadas no forno'."""
    first, *rest = adj.split(" ")
    if first in ("mais", "rico"):
        if first == "mais":
            return "mais " + bend(rest[0], g)
    if first in SAME or g == "m":
        return adj
    k = {"f": 0, "mp": 1, "fp": 2}[g]
    if first in IRREGULAR:
        first = IRREGULAR[first].split()[k]
    elif first.endswith("o"):
        first = first[:-1] + ("a", "os", "as")[k]
    elif first.endswith("ês"):
        first = first[:-2] + ("esa", "eses", "esas")[k]
    elif k:
        first += "s" if first[-1] in "aei" else ""
        first = re.sub(r"al$", "ais", first)
    if first.endswith("tragos"):
        first = "integrais"
    if rest[:1] == ["e"]:
        rest = ["e", bend(" ".join(rest[1:]), g)]
    return " ".join([first, *rest])


def _listing(words):
    words = list(dict.fromkeys(words))
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " e " + words[-1]


def _lex(words):
    """Junta expressões de até 4 palavras. None quando alguma palavra é desconhecida."""
    out, i = [], 0
    while i < len(words):
        for n in range(min(4, len(words) - i), 0, -1):
            w = " ".join(words[i:i + n])
            if w in PHRASES or n == 1 and (w in GLUE or w in FILLED):
                out.append(w)
                i += n
                break
        else:
            if words[i] not in DROP:
                return None
            i += 1
    return out


def _phrase(toks):
    """Um grupo nominal: (texto, complementos do fim, gênero) ou None."""
    ends = []
    while toks and toks[0] in E and len(toks) > 1:
        ends.append(E[toks[0]])
        toks = toks[1:]
    post = []
    while len(toks) > 1 and toks[-1] in A and toks[-1] not in I and toks[-1] not in D:  # "Chicken Alfredo"
        post.insert(0, toks[-1])
        toks = toks[:-1]
    if not toks:
        return None
    head, toks = toks[-1], toks[:-1]
    if head in W:
        (name, g), kind = W[head], "i"
    elif head in C and toks and toks[-1] in I and (head not in D or head in ("roast",)):
        animal = I[toks[-1]][0]
        name, g, kind, toks = f"{C[head][0]} de {animal}", C[head][1], "i", toks[:-1]
    elif head in D:
        (name, g), kind = D[head], "d"
    elif head in I:
        (name, g), kind = I[head], "i"
    elif head in C:
        (name, g), kind = C[head], "i"
    else:
        return None
    # "Spinach and Feta Stuffed Chicken": o que vem antes do particípio é o recheio.
    filled = ""
    for k in range(len(toks) - 1, 0, -1):
        if toks[k] in FILLED and toks[k - 1] in I | W:
            j = k
            while j > 0 and (toks[j - 1] in I or toks[j - 1] in W or toks[j - 1] == "and"):
                j -= 1
            things = [(I | W)[t][0] for t in toks[j:k] if t != "and"]
            if len(things) and toks[j:k][0] != "and":
                extra = toks[k + 1:]
                filled, toks = f"{FILLED[toks[k]]} {_listing(things)}", toks[:j] + extra
            break
    adj, mods, waiting = [], [], []
    for k, t in enumerate(toks):
        if t == "and":
            continue
        if t in E and t not in A:
            ends.append(E[t])
        elif t in I or t in W:
            n, ng = (I | W)[t]
            mods.append(" ".join([n, *(bend(A[a], ng) for a in waiting)]))
            waiting = []
        elif t in A:
            # preparo colado num ingrediente fica com ele: "roasted tomato soup"
            nxt = toks[k + 1] if k + 1 < len(toks) else None
            if nxt and nxt in I and kind == "d" and t in COOKED:
                waiting.append(t)
            else:
                adj.append(t)
        elif t in D:
            mods.append(D[t][0])
        else:
            return None
    if len(mods) > 3 or len(adj) + len(post) > 3:
        return None
    adj = list(dict.fromkeys(adj))
    late = [a for a in adj if re.match(r"(?:de|do|da|no|na|ao|à|em|com|para) ", A[a])]  # "ao curry", "do Texas": depois dos ingredientes
    adj = [a for a in adj if a not in late]
    place = [a for a in adj if a in PLACES]
    looks = [a for a in adj if a not in place]
    near = [bend(A[a], g) for a in looks if a in COOKED or A[a].split()[0].endswith(("ado", "ido"))]
    mood = [bend(A[a], g) for a in looks if bend(A[a], g) not in near]
    mood = [m for m in dict.fromkeys(mood)]
    text = " ".join([name, *dict.fromkeys(near), *(bend(A[a], g) for a in place), *([_listing(mood)] if mood else [])])
    if mods:
        bare = kind == "d" and not (name.startswith("mingau de") or " de " in name or " com " in name)
        text += (" de " if bare else " com ") + _listing(mods)
    with_ = [A[a][4:] for a in late if A[a].startswith("com ") and a != "spiced"]
    text += "".join(" " + bend(A[a], g) for a in post) + "".join(" " + A[a] for a in late if A[a][4:] not in with_)
    if with_:
        text += (" e " if " com " in text else " com ") + _listing(with_)
    if filled:
        text += " " + bend(filled, g)
    return text, ends, g


def title_pt(text):
    raw = re.sub(r"[’`]", "'", text).strip()
    notes, tail = [], ""
    while m := re.search(r"\s*(?:\(([^()]*)\)|(?:,| -+|--+|:)\s*([^-,()]+))\s*$", raw):  # "(Vegan)", "- Crock Pot", ", Chinese Style"
        words = _lex(re.sub(r"[-/&]", " ", (m[1] or m[2] or "").lower()).replace("quick and easy", "quick easy").split())
        if not words or not set(words) - {"and"} or not all(w in A or w in E or w == "and" for w in words) or not raw[:m.start()].strip():
            break
        notes, raw = [[w for w in words if w != "and"], *notes], raw[:m.start()]
    if m := re.search(r"\s*\(([^()]*)\)\s*$", raw):
        inside = title_pt(m[1]) if not re.fullmatch(r"[\w\s]{1,12}", m[1]) or m[1].lower() in E else None
        low = m[1].lower().replace("-", " ")
        inside = E.get(low) or inside
        if not inside:
            return None
        if m[1].lower() in I and re.search(rf"\b{re.escape(inside.lower()[:5])}", (title_pt(raw[:m.start()]) or "").lower()):
            return title_pt(raw[:m.start()])  # "Eggplant (Aubergine)"
        tail, raw = f" ({inside.strip('()').lower()})", raw[:m.start()]
    number = ""
    if m := re.search(r"\s+(?:#\s?\d+|I{2,3}|IV|V|\d)$", raw):
        number, raw = " " + m[0].strip(), raw[:m.start()]
    s = raw.lower().replace("é", "e").replace("è", "e").replace("ñ", "n").replace("w/", " with ").replace("&", " and ").replace("/", " and ").replace("bar-b-q", "bbq").replace("bar-b-que", "bbq")
    s = re.sub(r"[-‐–]", " ", s).replace("!", "").replace('"', "").replace(".", "")
    parts = []
    for block in s.split(","):
        toks = _lex(block.split())
        if not toks:
            return None
        parts.append(toks)
    if len(parts) > 1:  # "Chicken, Rice, and Beans"
        joined = []
        for p in parts:
            joined += [",", *p]
        toks = joined[1:]
    else:
        toks = parts[0]
    if "," in toks:
        plain = [t for t in toks if t not in (",", "and")]
        if all(t in I or t in COOKED for t in plain[:-1]) and plain[-1] in D and toks[-2] != ",":
            toks = plain
        else:
            last = len(toks) - 1 - toks[::-1].index(",")
            if "and" not in toks[last:] and "with" not in toks[last:] or toks[-1] in D and "and" in toks[last:] and "with" not in toks[:last]:
                return None
            toks = [t for i, t in enumerate(toks) if not (t == "," and i + 1 < len(toks) and toks[i + 1] in GLUE)]
    # Corta nos conectores. "X and Y Soup" continua junto.
    chunks, glue = [[]], []
    for i, t in enumerate(toks):
        if t in GLUE and t not in A and t not in I:
            left, right = chunks[-1], toks[i + 1:]
            stop = next((k for k, x in enumerate(right) if x in GLUE and GLUE[x] != "e"), len(right))
            part = right[:stop]
            if GLUE[t] == "e" and left and part and all(x in A or x in E for x in left):
                continue
            if GLUE[t] == "e" and left and part and all(x in I or x in A or x in E for x in left) and left[-1] in I and (part[-1] in D or any(x in FILLED for x in part[:-1]) and len(part) > 2) and not any(x in GLUE for x in part[:-1]) \
                    and part[-1] not in ("chips", "toast", "rolls", "roll", "bread", "pancakes", "muffins", "filling", "topping", "stuffing", "dip", "dumplings", "biscuits", "gravy", "fries", "sauce", "dressing", "lunch", "dinner"):
                chunks[-1].append("and")
                continue
            if GLUE[t] == "e" and len(part) > 1 and part[-1] in MEATS and part[-2] in I and part[-2] not in MEATS and all(x in I and x not in MEATS for x in left):
                chunks[-1].append("and")  # "Lime and Garlic Chicken"
                continue
            if not GLUE[t] or not left or not part:
                return None
            glue.append(GLUE[t])
            chunks.append([])
        else:
            chunks[-1].append(t)
    out, ends, first = "", [], "m"
    for i, c in enumerate(chunks):
        p = _phrase(c)
        if not p:
            return None
        first = p[2] if i == 0 else first
        out += (", " if i and glue[i - 1] == "," else f" {glue[i - 1]} " if i else "") + p[0]
        ends += p[1]
    for words in notes:
        said = [E[w] if w in E else bend(A[w], first) for w in words]
        tail += f" ({_listing(said).replace('(', '').replace(')', '')})"
    out = re.sub(r"\bde (molho|salsa) de\b", r"de \1 de", out)
    out += "".join(" " + e for e in dict.fromkeys(ends)) + tail + number
    return out[:1].upper() + out[1:]


# Quem assina o prato. "'s" de prato ("Shepherd's Pie") é resolvido antes, pela gramática.
OWNERS = {"grandma": "da vovó", "granny": "da vovó", "grandmother": "da vovó", "nana": "da vovó", "grandpa": "do vovô", "mom": "da mamãe", "mum": "da mamãe", "mama": "da mamãe", "momma": "da mamãe", "mother": "da mamãe",
          "dad": "do papai", "daddy": "do papai", "father": "do papai", "poor man": "simples", "lover": None, "hunter": None, "shepherd": None, "farmer": None, "baker": None, "chef": "do chef", "world": None, "goat": None, "sheep": None,
          "what": None, "it": None, "that": None, "here": None, "let": None, "s'more": None, "confectioner": None, "men": None, "women": None, "kid": None, "devil": None, "general tso": None, "general tao": None, "gentleman": None}
NOISE = [  # o que sai do título antes de tentar de novo, e o que entra no fim
    (r"[®™*]|\s+!+|!+$|\.$", "", ""), (r"\s+(?:I|#\s?[A-Z]?\d+)$", "", ""), (r"(?i)\s+recipes?\b(?! for)", "", ""), (r"(?i)^(?:the )?(?:world's |absolutely |almost )?(?:best|perfect|ultimate|famous|awesome|amazing)(?: ever)?\s+", "", ""),
    (r"(?i)\s*\b(?:in (?:the|an) )?instant pot\b\s*", " ", " na panela de pressão elétrica"), (r"(?i)\s*\b(?:in (?:the|an) )?pressure[- ]cooker\b\s*", " ", " na panela de pressão"),
    (r"(?i)\s+for (?:two|2)$", "", " para dois"), (r"(?i)^(?:ww|weight watchers)\s+|\s+-?\s*(?:ww|weight watchers)$", "", " (Vigilantes do Peso)"), (r"(?i)^copycat\s+|\s+copycat$", "", " (imitação)"),
    (r"(?i)^hungry girl\s+", "", " (Hungry Girl)")]


def kin(who):
    """'Aunt Mary' -> 'da tia Mary'."""
    first, _, rest = who.partition(" ")
    return {"aunt": f"da tia {rest}", "auntie": f"da tia {rest}", "uncle": f"do tio {rest}", "grandma": f"da vovó {rest}", "mama": f"da mamãe {rest}", "chef": f"do chef {rest}"}.get(first.lower() if rest else "", "de " + who)


def title_any(text):
    """title_pt com uma segunda tentativa: tira enfeites ("World's Best", "Recipe", "I") e o nome de quem assina."""
    if done := title_pt(text):
        return done
    raw, end = re.sub(r"[’`]", "'", text).strip(), ""
    for rx, new, tail in NOISE:
        raw, n = re.subn(rx, new, raw)
        raw, end = raw.strip(" -"), end + (tail if n else "")
    if m := re.match(r"((?:[A-Z][\w.&-]*\s){0,2}[A-Z][\w.-]*)(?:'s|(?<=s)')\s+(?=\w)", raw):
        who = m[1]
        by = OWNERS.get(who.lower(), "" if not (set(who.lower().split()) & (set(A) | set(E) | set(I) | set(D))) else None)
        if by is not None and (rest := title_pt(raw[m.end():])):
            return f"{rest} {by or kin(who)}{end}"
    return done + end if raw != text and raw and (done := title_pt(raw)) else None


if __name__ == "__main__":
    import json
    import random
    import sys
    from pathlib import Path
    rows = [json.loads(x)["title"] for x in open(Path(__file__).resolve().parents[1] / "data/normalized/foodcom.jsonl", encoding="utf-8")]
    done = [(t, title_any(t)) for t in rows]
    print(f"{sum(bool(p) for _, p in done) / len(done):.1%} dos títulos")
    random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    for t, p in random.sample([d for d in done if d[1]], 70):
        print(t, "|", p)
