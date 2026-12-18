import React from 'react';
import {AbsoluteFill,Composition,registerRoot,useCurrentFrame,interpolate} from 'remotion';
function Title({title}){
 const frame=useCurrentFrame();
 const opacity=interpolate(frame,[0,12,52,59],[0,1,1,0],{extrapolateLeft:'clamp',extrapolateRight:'clamp'});
 return <AbsoluteFill style={{background:'linear-gradient(120deg,#101b30,#172f44)',display:'flex',alignItems:'center',justifyContent:'center',padding:64,fontFamily:'Arial,sans-serif'}}><div style={{opacity,color:'#ecf4ff',fontSize:56,fontWeight:700,textAlign:'center',direction:'auto',borderInlineStart:'6px solid #3bd5b0',padding:32}}>{title}</div></AbsoluteFill>
}
registerRoot(()=> <Composition id="Title" component={Title} width={1280} height={720} fps={30} durationInFrames={60} defaultProps={{title:'Frame Studio',width:1280,height:720}} calculateMetadata={({props})=>({width:props.width,height:props.height})}/>);
