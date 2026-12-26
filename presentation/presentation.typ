// Compiler : typst compile presentation/presentation.typ
// Les chiffres viennent de donnees.json, produit par extraire.py.
#let d = json("donnees.json")

// ---------- Thème (couleurs du site) ----------
#let mer = rgb("#0b1726")
#let terre = rgb("#17283d")
#let encre = rgb("#e6eef7")
#let gris = rgb("#9fb3c8")
#let trait = rgb("#2c4a69")
#let jaune = rgb("#ffd166")
#let vert = rgb("#2ec4b6")
#let rose = rgb("#ff7b8a")

#set document(title: "Fouille, Extraction et Visualisation de données – Radar de Vol", author: "Alexandre Lou-Poueyou")
#set page(paper: "presentation-16-9", fill: mer, margin: (x: 1.6cm, top: 1.1cm, bottom: 1.4cm),
  footer: context {
    let n = counter(page).get().first()
    if n > 1 { set text(11pt, fill: gris); align(right)[#n] }
  })
#set text(font: ("Fira Sans", "DejaVu Sans"), size: 17pt, fill: encre, lang: "fr")
#set par(leading: 0.6em)
#show heading.where(level: 1): it => { pagebreak(weak: true); block(below: 0.8em, text(24pt, weight: "semibold", it.body)) }

#let fr(x, n: 0) = str(calc.round(x, digits: n)).replace(".", ",").replace("-", "−")
#let evol(a, b) = { let v = calc.round(100 * (b / a - 1)); [#if v > 0 [+]#fr(v) %] }
#let source(corps) = place(bottom + left, dy: 0.55cm, text(11pt, fill: gris, corps))
#let legende(corps) = text(14pt, fill: gris, corps)
#let chiffre(valeur, corps, couleur: jaune) = block(below: 1.1em)[
  #text(38pt, weight: "bold", fill: couleur, valeur) \
  #text(16pt, corps)
]
#let colonnes(gauche, droite, tailles: (17.4cm, 1fr)) = grid(columns: tailles, column-gutter: 1cm, gauche, droite)

// ---------- Graphiques ----------
// series : ((valeurs, couleur, nom, décalage vertical du nom), …) ; marques : ((position, texte), …)
#let courbe(series, etiquettes, ymax, pas, w: 17.4cm, h: 9cm, unite: "", marques: (), marge: 0cm) = {
  let g = 1.3cm
  let pw = w - g - marge
  let n = series.first().at(0).len()
  let X(i) = g + pw * i / (n - 1)
  let Y(v) = h * (1 - v / ymax)
  block(width: w, height: h + 0.9cm, {
    for k in range(int(ymax / pas) + 1) {
      let y = Y(k * pas)
      place(dx: g, dy: y, line(length: pw, stroke: 0.6pt + trait))
      place(dx: 0cm, dy: y - 0.2cm, box(width: g - 0.2cm, align(right, text(12pt, fill: gris, fr(k * pas, n: 1) + unite))))
    }
    for (i, t) in etiquettes {
      place(dx: X(i) - 1.5cm, dy: h + 0.3cm, box(width: 3cm, align(center, text(12pt, fill: gris, t))))
    }
    for (i, t) in marques {
      place(dx: X(i), dy: 0cm, line(angle: 90deg, length: h, stroke: (paint: encre, thickness: 1pt, dash: "dashed")))
      place(dx: X(i) + 0.2cm, dy: 0.1cm, text(13pt, t))
    }
    for (v, c, nom, dec) in series {
      place(curve(stroke: (paint: c, thickness: 2.6pt, join: "round"),
        curve.move((X(0), Y(v.first()))),
        ..v.enumerate().slice(1).map(((i, x)) => curve.line((X(i), Y(x))))))
      if nom != none {
        place(dx: X(n - 1) + 0.2cm, dy: Y(v.last()) - 0.2cm + dec, box(width: marge - 0.2cm, text(14pt, fill: c, weight: "medium", nom)))
      }
    }
  })
}
#let annees(mois) = mois.enumerate().filter(((i, m)) => m.ends-with("-01")).map(((i, m)) => (i, m.slice(0, 4)))

// lignes : ((nom, avant, après), …)
#let paires(lignes, avant, apres, w: 17.4cm, nom: 4.4cm, haut: 0.42cm, ecart: 0.42cm) = {
  let m = calc.max(..lignes.map(l => calc.max(l.at(1), l.at(2))))
  let place-barre = w - nom - 3.6cm
  let barre(v, c) = box(height: haut, stack(dir: ltr, spacing: 0.15cm,
    rect(width: calc.max(place-barre * v / m, 0.04cm), height: haut, fill: c), align(horizon, text(12pt, fill: c, fr(v)))))
  legende[#text(fill: gris)[■ #avant] #h(0.6cm) #text(fill: jaune)[■ #apres]]
  v(0.1cm)
  grid(columns: (nom, 1fr, 1.9cm), row-gutter: ecart, align: (left + horizon, left + horizon, right + horizon),
    ..lignes.map(((n, a, b)) => (text(16pt, n), stack(spacing: 0.08cm, barre(a, gris), barre(b, jaune)),
      text(16pt, weight: "semibold", evol(a, b)))).flatten())
}

// ---------- 1. Titre ----------
#let ech = 29.7cm / 360
#place(top + left, dx: -1.6cm, dy: -0.4cm, block(width: 29.7cm, height: 150 * ech, clip: true, {
  for (lo, la, n) in d.couverture {
    let f = calc.min(1, calc.log(1 + n * 8) / 2.6)
    place(dx: (lo + 180) * ech, dy: (80 - la - 2) * ech,
      square(size: 2 * ech - 0.25pt, fill: color.mix((mer, 100% - f * 100%), (jaune, f * 100%))))
  }
}))
#place(bottom + left, block(width: 100%)[
  #text(20pt, fill: gris)[Fouille, Extraction et Visualisation de données] \
  #text(48pt, weight: "bold")[Radar de Vol] \
  #text(20pt)[Alexandre Lou-Poueyou]
  #v(0.1cm)
  #legende[Dix ans de trafic aérien mondial, un jour par mois · Carte : avions en vol le 1#super[er] octobre 2026, données ADS-B Exchange]
])

// ---------- 2. Données ----------
= Nous avons photographié le ciel #d.nb_mois fois en dix ans
#v(0.3cm)
#grid(columns: (1fr, 1fr, 1fr), column-gutter: 1cm,
  chiffre([#d.nb_mois jours])[le 1#super[er] de chaque mois, de juillet 2016 à décembre 2026],
  chiffre([173 relevés])[par jour, un toutes les 8 min 20 (58 par jour au début)],
  chiffre([13 Go])[de fichiers compressés, lus en parallèle],
)
#v(0.4cm)
Chaque avion émet sa position (ADS-B). Des récepteurs bénévoles la captent, et ADS-B Exchange publie le résultat.

#v(0.2cm)
*Notre mesure :* le nombre moyen d'avions en vol au même instant.

#v(0.2cm)
Nous la calculons par région, compagnie, type d'appareil, altitude et heure.
#source[Trois journées sont incomplètes : octobre 2017, juin 2018 et décembre 2019.]

// ---------- 3. Piège ----------
= Un seul jour par mois : la date choisie peut fausser la lecture
#let fm = calc.max(..d.fedex.map(x => x.at(1)))
#colonnes[
  #legende[Avions FedEx en vol selon le jour de la semaine du 1#super[er] du mois, moyenne 2024–2026]
  #v(0.3cm)
  #grid(columns: (1fr,) * 7, column-gutter: 0.5cm, align: center + bottom,
    ..d.fedex.map(((j, v, n)) => stack(spacing: 0.2cm, text(16pt, fr(v)),
      rect(width: 100%, height: 7.4cm * v / fm, fill: if v < 30 { jaune } else { trait }), text(15pt, fill: gris, j))))
][
  #v(0.8cm)
  FedEx vole près de quatre fois moins un lundi qu'un mardi.

  #v(0.3cm)
  Autre biais : le nombre de récepteurs augmente avec les années.

  #v(0.3cm)
  *Notre règle :* comparer des dates proches ou des parts, jamais des totaux éloignés.
]
#source[4 à 6 dates par jour de la semaine. Journées en heure UTC.]

// ---------- 4. Covid ----------
#let ia = d.covid.mois.position(m => m == "2020-04")
= Avril 2020 : −#fr(100 - d.covid.europe.at(ia))~% en Europe, −#fr(100 - d.covid.amerique.at(ia))~% en Amérique du Nord
#legende[Avions en vol, avril 2019 = 100]
#v(0.2cm)
#courbe(((d.covid.europe, jaune, "Europe", 0cm), (d.covid.amerique, vert, "Amérique du Nord", 0cm)),
  annees(d.covid.mois), 175, 25, w: 26cm, h: 9.2cm, marge: 4.2cm, marques: ((ia, "avril 2020"),))
#source[Le creux de janvier 2021 en Amérique du Nord tombe un jour férié, comme chaque 1#super[er] janvier.]

// ---------- 5. Covid par type ----------
= Les avions de ligne s'arrêtent, les petits avions volent encore
#colonnes[
  #paires(d.covid_types, "1er avril 2019", "1er avril 2020", ecart: 0.5cm)
][
  #v(0.9cm)
  Le Cessna 172 et le Piper PA-28, avions d'école et de loisir, sont aussi nombreux qu'un an plus tôt.

  #v(0.3cm)
  Le Boeing 767, très utilisé pour le fret, recule peu.

  #v(0.3cm)
  La part du trafic sous 10~000 pieds passe de #fr(d.basse.at(0)) à #fr(d.basse.at(1)) %.
]
#source[Avions en vol au même instant, monde. Lundi en 2019, mercredi en 2020. Types manquants en 2020 retrouvés par l'identifiant de l'appareil.]

// ---------- 6. Ukraine ----------
= Depuis mars 2022, le ciel du centre de l'Ukraine est vide
#let iu = d.ukraine.mois.position(m => m == "2022-03")
#colonnes[
  #legende[Avions en vol au même instant, centre de l'Ukraine]
  #v(0.2cm)
  #courbe(((d.ukraine.v, jaune, none, 0cm),), annees(d.ukraine.mois), 10, 2, marques: ((iu, "1er mars 2022"),))
][
  #v(0.8cm)
  L'invasion russe commence le 24 février 2022.

  #v(0.3cm)
  Jusqu'en décembre 2026, nous n'y captons plus que de rares avions isolés.

  #v(0.3cm)
  Un premier découpage, trop large, captait les pays voisins et masquait la fermeture.
]
#source[Zone : 47–51° N, 30–36° E.]

// ---------- 7. Russie ----------
= Le ciel russe se ferme aux Européens, pas aux Chinois
#colonnes(tailles: (18.2cm, 1fr))[
  #legende[Avions en vol au-dessus de la Russie, par groupe de compagnies]
  #v(0.2cm)
  #courbe(((d.russie.chine, gris, "Chine", 0cm), (d.russie.japon_coree, vert, "Japon, Corée", -0.4cm), (d.russie.europe, jaune, "Europe", 0.15cm)),
    annees(d.russie.mois), 10, 2, w: 18.2cm, marge: 3.1cm, marques: ((iu, "1er mars 2022"),))
][
  #v(0.8cm)
  L'UE ferme son ciel aux avions russes le 27 février 2022, et Moscou riposte.

  #v(0.3cm)
  Les huit compagnies européennes suivies ne sont plus captées au 1#super[er] mars.

  #v(0.3cm)
  Les japonaises et coréennes suivent un mois plus tard.
]
#source[Europe : AFR, BAW, DLH, FIN, KLM, SAS, LOT, VIR. Japon, Corée : JAL, ANA, KAL, AAR. Chine : CCA, CES, CSN, CHH, CSC. Petits effectifs. Date : Al Jazeera.]

// ---------- 8. Moyen-Orient, cartes ----------
#let ifev = d.orient.mois.position(m => m == "2026-02")
#let (o1, o2) = (d.orient.v.at(ifev), d.orient.v.at(ifev + 1))
#let carte(cells, titre) = {
  let e = 11.9cm / 32
  let k = 0.88 // resserre les latitudes pour garder des formes réalistes
  let P(p) = ((p.at(0) - 32) * e, (42 - p.at(1)) * e * k * 0.92)
  legende(titre)
  v(-0.2cm)
  block(width: 11.9cm, height: 30 * e * k * 0.92, fill: terre, clip: true, {
    for (lo, la, n) in cells {
      let (x, y) = P((lo, la + 2))
      let f = calc.min(1, 0.12 + calc.sqrt(n / 7))
      place(dx: x, dy: y, rect(width: 2 * e, height: 2 * e * k * 0.92, fill: jaune.transparentize(100% - f * 90%)))
    }
    for l in d.orient.frontieres {
      place(curve(stroke: 0.7pt + gris, curve.move(P(l.first())), ..l.slice(1).map(p => curve.line(P(p)))))
    }
  })
}
= En un mois, le Moyen-Orient perd #fr(100 * (1 - o2 / o1)) % de ses avions
#grid(columns: (1fr, 1fr), column-gutter: 0.7cm,
  carte(d.orient.avant)[1#super[er] février 2026 : #fr(o1) avions en vol],
  carte(d.orient.pendant)[1#super[er] mars 2026 : #fr(o2) avions en vol])
#v(0.1cm)
#text(17pt)[Le 28 février, après les frappes américaines et israéliennes sur l'Iran, les pays du Golfe ferment leur ciel.]
#source[Deux dimanches, donc comparables. Plus la case est claire, plus il y a d'avions. Contexte : The National, 28/02/2026.]

// ---------- 9. Moyen-Orient, reprise ----------
= Le trafic s'effondre en mars, puis remonte nettement en juillet
#colonnes[
  #legende[Avions en vol au même instant, Moyen-Orient]
  #v(0.2cm)
  #courbe(((d.orient.v, jaune, none, 0cm),), annees(d.orient.mois) + ((d.orient.mois.position(m => m == "2026-07"), "juillet"),),
    350, 50, marques: ((ifev + 1, "1er mars 2026"),))
][
  #legende[Avant et après, par compagnie]
  #v(0.1cm)
  #set text(16pt)
  #table(columns: (1fr, auto, auto), stroke: none, inset: (x: 0.1cm, y: 0.24cm), align: (left, right, right),
    table.hline(stroke: 0.6pt + trait),
    table.header([], text(fill: gris)[fév.], text(fill: gris)[mars]),
    table.hline(stroke: 0.6pt + trait),
    ..d.orient.cies.map(((n, a, b)) => (n, fr(a), text(fill: jaune, weight: "semibold", fr(b)))).flatten())
  #v(0.2cm)
  En décembre 2026, le trafic atteint #fr(d.orient.v.last()) avions, contre #fr(d.orient.v.at(11)) un an plus tôt.
]
#source[Région : 12–42° N, 32–63° E, Turquie de l'Est comprise.]

// ---------- 10. 737 MAX ----------
= Le 737 MAX disparaît pendant près de deux ans
#let im = d.max.mois.position(m => m == "2019-04")
#let ir = d.max.mois.position(m => m == "2020-12")
#colonnes[
  #legende[Boeing 737 MAX en vol au même instant, monde]
  #v(0.2cm)
  #courbe(((d.max.v, jaune, none, 0cm),), annees(d.max.mois), 250, 50, marques: ((im, "avril 2019"), (ir, "décembre 2020")))
][
  #v(0.8cm)
  Après deux accidents, la FAA l'immobilise le 13 mars 2019.

  #v(0.3cm)
  D'un mois à l'autre, il passe de #fr(d.max.v.at(im - 1)) avions en vol à moins de un.

  #v(0.3cm)
  La FAA lève l'interdiction le 18 novembre 2020. La reprise est progressive.
]
#source[Types B37M, B38M et B39M. Dates : Wikipédia, « Boeing 737 MAX groundings ».]

// ---------- 11. Renouvellement ----------
= Les moyen-courriers de nouvelle génération prennent la relève
#colonnes(tailles: (18.2cm, 1fr))[
  #legende[Part de la nouvelle génération parmi les avions en vol de chaque famille]
  #v(0.2cm)
  #courbe(((d.flotte.airbus, vert, "A320neo", 0cm), (d.flotte.boeing, jaune, "737 MAX", 0cm)),
    annees(d.flotte.mois).filter(((i, a)) => calc.odd(int(a))), 60, 10, w: 18.2cm, marge: 2.7cm, unite: " %")
][
  #v(0.8cm)
  Fin 2026, un Airbus de la famille A320 en vol sur deux est un neo.

  #v(0.3cm)
  Boeing suit avec retard, après l'arrêt du MAX.

  #v(0.3cm)
  Une part dépend moins du nombre de récepteurs : la tendance longue est ici lisible.
]
#source[A19N, A20N, A21N parmi les A319, A320, A321 ; B37M, B38M, B39M parmi les 737-600 à 737-900.]

// ---------- 12. Décembre 2026 ----------
= Décembre 2026 : une baisse que nous n'expliquons pas encore
#colonnes(tailles: (13.4cm, 1fr))[
  #legende[Avions en vol en Europe selon l'heure UTC]
  #v(0.2cm)
  #courbe(((d.dec.h2025, gris, "2025", -0.2cm), (d.dec.h2026, jaune, "2026", 0.2cm)),
    ((0, "0 h"), (6, "6 h"), (12, "12 h"), (18, "18 h"), (23, "23 h")), 3500, 500, w: 13.4cm, h: 8.9cm, marge: 1.3cm)
][
  #paires(d.dec.cies.slice(0, 5), "1er déc. 2025", "1er déc. 2026", w: 12cm, nom: 3cm, haut: 0.32cm, ecart: 0.3cm)
  #v(0.3cm)
  #set text(16pt)
  Des coupes d'hiver ont été annoncées, mais bien plus faibles : environ 7,5 % des sièges chez Ryanair.

  *À vérifier :* météo, grève ou défaut de captation ce jour-là.
]
#source[Lundi en 2025, mardi en 2026. Coupes d'hiver : presse spécialisée, chiffres variables selon les sources.]

// ---------- 13. Conclusion ----------
= Un jour par mois montre les crises, pas la croissance
#v(0.3cm)
#grid(columns: (1fr, 1fr), column-gutter: 1.6cm,
  [
    #text(fill: vert, weight: "semibold")[Ce que les données montrent bien]
    #v(0.1cm)
    - les fermetures d'espace aérien ;
    - l'arrêt d'un modèle d'avion ;
    - le renouvellement des flottes.
  ],
  [
    #text(fill: jaune, weight: "semibold")[Ce qu'elles ne permettent pas]
    #v(0.1cm)
    - comparer les totaux de 2016 et de 2026 ;
    - séparer un événement d'un simple effet de date ;
    - suivre un pays : nos régions sont des rectangles.
  ])
#v(0.8cm)
*La suite :* utiliser les vraies frontières des pays et vérifier décembre 2026 avec une autre source.

#v(0.2cm)
Le site du projet permet d'explorer les mêmes données : radar animé, carte de densité et analyses.
