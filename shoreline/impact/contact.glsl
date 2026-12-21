// The coarse solver stores the height of dry stone in surface cells.
// Only the upper side of the impact patch is submerged at all times.
// Use the wet extension inside this patch with a symmetric 5-tap filter.
float local = (1.-smoothstep(.88,1.13,abs(p.x+1.86)))*smoothstep(.32,.74,p.y)*(1.-smoothstep(1.55,1.94,p.y));
float level=mix(s.r,(aux.r-.5)/.85,rock);
if(local>0.){
 vec2 dx=vec2(.043,0.),dy=dx.yx;
 float surround=sampleAt(shore,p+dx,t).r+sampleAt(shore,p-dx,t).r+sampleAt(shore,p+dy,t).r+sampleAt(shore,p-dy,t).r;
 level=mix(level,((surround+aux.r*4.)*.125-.5)/.85,local);
 h=mix(h,texture2D(heightFine,uvAt(p)).b*2.-1.,local);
 rock=mix(rock,1.,local);
}
