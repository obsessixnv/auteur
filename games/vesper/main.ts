rule("vesper",w=>{
  const g=beginFrame(w);
  g.s.stamp=0;
  tellStory(g);
  frameCamera(g);
  present(g);
  writeFrame(g);
});
