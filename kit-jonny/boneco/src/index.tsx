import React from "react";
import { Composition, registerRoot } from "remotion";
import { JonnyLayer } from "./JonnyLayer";
import D from "./dados.json";
const Root: React.FC = () => <Composition id="JonnyLayer" component={JonnyLayer} durationInFrames={D.n} fps={30} width={1080} height={1920} />;
registerRoot(Root);
