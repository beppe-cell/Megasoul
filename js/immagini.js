// Filo a parte che apre le immagini: su iPhone, altrimenti, ogni texture verrebbe decompressa mentre sale sulla scheda grafica, a gioco fermo.
self.onmessage = async ({ data: { n, b } }) => {
  try {
    const i = await createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), w = i.width, h = i.height, c = new OffscreenCanvas(w, h), x = c.getContext('2d', { willReadFrequently: true });
    x.drawImage(i, 0, 0); i.close(); const d = x.getImageData(0, 0, w, h).data.buffer; c.width = c.height = 1; self.postMessage({ n, w, h, d }, [d]);
  } catch (e) { self.postMessage({ n }); }
};
