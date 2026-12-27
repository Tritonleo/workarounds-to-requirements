"""Two preselected protective controls per task. Checked against the human fixture sources."""
PAIRS = dict(line.split(' ',1) for line in """36f03cd bus gas
abb3991 babies movies
c46c6af bases analyses
c5de013 person human
d4f87f1 man human
f663b1d whisky day
8a989b7 enterprises crises
34064dd cactus virus
94ac6fe surprises analyses
bed7687 firmware fish
b2b4f12 day pony
2630dd7 fish sheep
86f29d6 news series
5940c9f fish sheep
88df830 pony day
0a94077 fish sheep
2a58035 mice lice
de7b35e atlas gas
d5d28cc buses analyses
057282a analyses diagnoses
8bbbc48 echo potato
5a4a0aa fish sheep
782732d cactus octopus
ed57765 news series
350b309 movies ponies
7ec8e1e gas bus
8e4d1f7 gas atlas
c05a6ce fish sheep
13dcc34 monies movies
6ea6c3d diagnosis analysis
57ddea0 wife life
e43bf69 wives knives
9ed8331 fish sheep
3c8e30c fish sheep
2b7f3e3 potato photo
98501f9 leaf proof
c87dead chateau hero
5df6cca wife knife
2827aa6 cactus bus
40e3a83 box matrix
1969b3a day category
03b137c tomato photo
619d29f man woman""".splitlines())
PAIRS = {c:v.split() for c,v in PAIRS.items()}
PAIRS.update({
    '6531047':['#f00','#ff'], 'eb787ef':['#ff0034','fff0a'], '2866bb1':['23:59','00:60'],
    'd457eca':['干𩸽','helloguy'], '12b27a2':['length','abcd'],
    'a18d57d':['rgba(255,255,255,.1)','rgba(255,255,255,.123)'],
    'b2a999d':['rgb(5%,5%,5%)','rgb(0,0,256)'], 'f81d857':['rgb(0,0,0)','rgb(4,4,5%)'],
    'fc31e6e':['02.29.2020','2014-02-15'], 'ff56dcf':['2020/02/29','2024'],
    '0836777':['2017-08-04','2024-'], 'b0d49bd':['02.29.2020','2014-02-15'],
    'c94bfde':['2017-08-04','2020/02/29'], 'acdebd6':['+1','+'],
    '1a802e2':['0','+'], 'e7f0363':['-0','+'], '044159d':['false','1.0'],
    '55ae11e':['-.123','.0'], 'cd92fb3':['+','-'], '2b70821':['3','7'],
    'b34a335':['0','65536'], '47f3492':['90,180','(,)'],
})
