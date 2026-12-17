rule("dive",world=>{
  const g=readDeck(world)
  tickVoyage(g)
  projection(g)
  display(g)
  saveDeck(g)
})
