import React, { useState } from 'react';
import styled from 'styled-components';
import VideoUploader from './components/VideoUploader';
import FrameSelector from './components/FrameSelector';
import BoundingBoxCanvas from './components/BoundingBoxCanvas';
import { sam2API, pivAPI, analysisAPI } from './services/api';

const AppContainer = styled.div`
  max-width: 1400px;
  margin: 0 auto;
  padding: 20px;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
`;

const Header = styled.header`
  text-align: center;
  padding: 30px 0;
  border-bottom: 2px solid #007bff;
  margin-bottom: 30px;
`;

const Title = styled.h1`
  color: #007bff;
  margin: 0;
`;

const Subtitle = styled.p`
  color: #666;
  margin: 10px 0 0 0;
`;

const Section = styled.section`
  margin: 30px 0;
  padding: 20px;
  background-color: #f8f9fa;
  border-radius: 8px;
`;

const SectionTitle = styled.h2`
  color: #333;
  border-bottom: 2px solid #dee2e6;
  padding-bottom: 10px;
  margin-bottom: 20px;
`;

const Grid = styled.div`
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
  gap: 20px;
  margin-top: 20px;
`;

const TwoColumnGrid = styled.div`
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 30px;
  margin-top: 20px;
  
  @media (max-width: 1200px) {
    grid-template-columns: 1fr;
  }
`;

const Button = styled.button`
  padding: 12px 24px;
  background-color: ${props => props.primary ? '#007bff' : '#28a745'};
  color: white;
  border: none;
  border-radius: 4px;
  font-size: 16px;
  cursor: pointer;
  transition: all 0.2s;
  margin: 10px 5px;
  
  &:hover {
    background-color: ${props => props.primary ? '#0056b3' : '#218838'};
  }
  
  &:disabled {
    background-color: #ccc;
    cursor: not-allowed;
  }
`;

const ResultsContainer = styled.div`
  margin-top: 30px;
  padding: 20px;
  background-color: white;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
`;

const VisualizationGrid = styled.div`
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
  gap: 20px;
  margin-top: 20px;
`;

const VisualizationCard = styled.div`
  padding: 15px;
  background-color: #f8f9fa;
  border-radius: 8px;
  text-align: center;
`;

const VisualizationImage = styled.img`
  max-width: 100%;
  height: auto;
  border-radius: 4px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.2);
`;

const StatusMessage = styled.div`
  padding: 15px;
  background-color: ${props => props.type === 'error' ? '#f8d7da' : '#d1ecf1'};
  color: ${props => props.type === 'error' ? '#721c24' : '#0c5460'};
  border-radius: 4px;
  margin: 15px 0;
`;

// Component to overlay mask and bounding box on original image
const MaskOverlay = ({ baseImage, maskImage, box, frameDimensions }) => {
  const canvasRef = React.useRef(null);
  const [loading, setLoading] = React.useState(true);

  React.useEffect(() => {
    if (!baseImage || !maskImage || !frameDimensions) return;

    console.log('Frame dimensions:', frameDimensions);

    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    
    // Set canvas internal resolution to match frame dimensions
    canvas.width = frameDimensions.width;
    canvas.height = frameDimensions.height;

    // Load both images
    const baseImg = new Image();
    const maskImg = new Image();
    
    let baseLoaded = false;
    let maskLoaded = false;

    const drawComposite = () => {
      if (!baseLoaded || !maskLoaded) return;

      console.log('Base image natural:', baseImg.naturalWidth, 'x', baseImg.naturalHeight);
      console.log('Mask image natural:', maskImg.naturalWidth, 'x', maskImg.naturalHeight);
      console.log('Base image displayed:', baseImg.width, 'x', baseImg.height);
      console.log('Mask image displayed:', maskImg.width, 'x', maskImg.height);
      console.log('Canvas size:', canvas.width, 'x', canvas.height);
      console.log('Box coordinates:', box);

      // Clear canvas
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // Draw base image - use natural dimensions
      ctx.drawImage(baseImg, 0, 0, baseImg.naturalWidth, baseImg.naturalHeight, 0, 0, canvas.width, canvas.height);

      // Draw mask - if mask has different natural dimensions, scale it properly
      ctx.globalAlpha = 1.0;
      ctx.drawImage(maskImg, 0, 0, maskImg.naturalWidth, maskImg.naturalHeight, 0, 0, canvas.width, canvas.height);

      // Draw bounding box - make it very visible for debugging
      ctx.globalAlpha = 1.0;
      
      // First, draw a semi-transparent fill to show the box area clearly
      ctx.fillStyle = 'rgba(255, 0, 0, 0.3)';
      ctx.fillRect(
        box[0], 
        box[1], 
        box[2] - box[0], 
        box[3] - box[1]
      );
      
      // Then draw the border
      ctx.strokeStyle = '#00ff00';
      ctx.lineWidth = 6;
      ctx.strokeRect(
        box[0], 
        box[1], 
        box[2] - box[0], 
        box[3] - box[1]
      );
      
      // Add text label to show we're drawing at the right coordinates
      ctx.fillStyle = '#00ff00';
      ctx.font = '20px Arial';
      ctx.fillText(`Box: [${box[0]}, ${box[1]}, ${box[2]}, ${box[3]}]`, box[0], box[1] - 10);

      setLoading(false);
    };

    baseImg.onload = () => {
      baseLoaded = true;
      drawComposite();
    };

    maskImg.onload = () => {
      maskLoaded = true;
      drawComposite();
    };

    baseImg.src = baseImage;
    maskImg.src = maskImage;

  }, [baseImage, maskImage, box, frameDimensions]);

  return (
    <div style={{ position: 'relative', width: '100%', maxWidth: '800px', margin: '0 auto' }}>
      <canvas
        ref={canvasRef}
        style={{
          width: '100%',
          height: 'auto',
          display: 'block',
          borderRadius: '4px',
          border: '1px solid #ddd'
        }}
      />
      {loading && <div style={{ textAlign: 'center', padding: '20px' }}>Loading...</div>}
    </div>
  );
};

function App() {
  const [videoSession, setVideoSession] = useState(null);
  const [redChannelFrame, setRedChannelFrame] = useState(null);  // Frame 140 for graft
  const [brightfieldFrame, setBrightfieldFrame] = useState(null);  // Frame 320 for tissue
  const [pivSession, setPivSession] = useState(null);
  const [graftBoxes, setGraftBoxes] = useState([]);  // Boxes for red channel
  const [tissueBoxes, setTissueBoxes] = useState([]);  // Boxes for brightfield
  const [sam2Results, setSam2Results] = useState(null);
  const [analysisResults, setAnalysisResults] = useState(null);
  const [processing, setProcessing] = useState(false);
  const [status, setStatus] = useState(null);
  const [generateHybridMask, setGenerateHybridMask] = useState(true);  // Toggle for hybrid mask

  const handleVideoUpload = (result) => {
    setVideoSession(result);
    setStatus({ type: 'success', message: 'Video uploaded successfully!' });
  };

  const handlePivUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    
    try {
      setProcessing(true);
      const result = await pivAPI.upload(file);
      setPivSession(result);
      setStatus({ type: 'success', message: 'PIV file uploaded successfully!' });
    } catch (err) {
      setStatus({ type: 'error', message: 'Failed to upload PIV file' });
    } finally {
      setProcessing(false);
    }
  };

  const runSegmentation = async () => {
    if (!videoSession || (!redChannelFrame && !brightfieldFrame)) {
      setStatus({ type: 'error', message: 'Please upload video and select frames' });
      return;
    }
    
    if (graftBoxes.length === 0 && tissueBoxes.length === 0) {
      setStatus({ type: 'error', message: 'Please draw at least one bounding box' });
      return;
    }
    
    try {
      setProcessing(true);
      setStatus({ type: 'info', message: 'Running SAM2 segmentation on both frames...' });
      
      const segmentations = [];
      let graftResultId = null;
      let tissueResultId = null;
      
      // Run segmentation on red channel frame (for graft) if available
      if (redChannelFrame && graftBoxes.length > 0) {
        const graftResult = await sam2API.segment(
          videoSession.session_id,
          redChannelFrame.index,
          graftBoxes,
          redChannelFrame.channel
        );
        graftResultId = graftResult.result_id;
        segmentations.push({
          type: 'graft',
          frame: redChannelFrame,
          result: graftResult
        });
      }
      
      // Run segmentation on brightfield frame (for tissue) if available
      if (brightfieldFrame && tissueBoxes.length > 0) {
        const tissueResult = await sam2API.segment(
          videoSession.session_id,
          brightfieldFrame.index,
          tissueBoxes,
          brightfieldFrame.channel
        );
        tissueResultId = tissueResult.result_id;
        segmentations.push({
          type: 'tissue',
          frame: brightfieldFrame,
          result: tissueResult
        });
      }
      
      // Generate hybrid mask if both segmentations exist and option is enabled
      let hybridMaskResult = null;
      if (generateHybridMask && graftResultId && tissueResultId) {
        setStatus({ type: 'info', message: 'Generating hybrid mask...' });
        hybridMaskResult = await sam2API.generateHybridMask(graftResultId, tissueResultId);
      }
      
      setSam2Results({
        segmentations,
        generateHybridMask,
        hybridMask: hybridMaskResult
      });
      setStatus({ type: 'success', message: 'Segmentation completed!' });
    } catch (err) {
      setStatus({ type: 'error', message: 'Segmentation failed: ' + err.message });
    } finally {
      setProcessing(false);
    }
  };

  const runAnalysis = async () => {
    if (!pivSession || !sam2Results) {
      setStatus({ type: 'error', message: 'Please complete segmentation and upload PIV data' });
      return;
    }
    
    try {
      setProcessing(true);
      setStatus({ type: 'info', message: 'Running PIV analysis...' });
      
      // Determine which result ID to use
      let resultId;
      if (sam2Results.hybridMask) {
        // Use hybrid mask result if available
        resultId = sam2Results.hybridMask.result_id;
      } else if (sam2Results.segmentations && sam2Results.segmentations.length > 0) {
        // Otherwise use the first segmentation result
        resultId = sam2Results.segmentations[0].result.result_id;
      } else {
        setStatus({ type: 'error', message: 'No segmentation results available' });
        setProcessing(false);
        return;
      }
      
      const result = await analysisAPI.run(
        pivSession.session_id,
        resultId,
        sam2Results.hybridMask ? 'hybrid' : 'single'
      );
      
      setAnalysisResults(result);
      setStatus({ type: 'success', message: 'Analysis completed!' });
    } catch (err) {
      setStatus({ type: 'error', message: 'Analysis failed: ' + err.message });
    } finally {
      setProcessing(false);
    }
  };

  return (
    <AppContainer>
      <Header>
        <Title>🔬 SAM2 PIV Analysis Platform</Title>
        <Subtitle>Interactive Segmentation and Particle Image Velocimetry Analysis</Subtitle>
      </Header>
      
      {status && (
        <StatusMessage type={status.type}>
          {status.message}
        </StatusMessage>
      )}
      
      <Section>
        <SectionTitle>Step 1: Upload Video</SectionTitle>
        <VideoUploader onUploadComplete={handleVideoUpload} />
      </Section>
      
      {videoSession && (
        <Section>
          <SectionTitle>Step 2: Select Frames</SectionTitle>
          <Grid>
            <div>
              <h3>Red Channel Frame (for graft segmentation)</h3>
              <p>Select frame ~140 where graft is visible in red channel</p>
              <FrameSelector
                sessionId={videoSession.session_id}
                videoInfo={videoSession.video_info}
                onFrameSelect={setRedChannelFrame}
                defaultFrame={140}
                label="Red Channel"
              />
            </div>
            
            <div>
              <h3>Brightfield Frame (for tissue segmentation)</h3>
              <p>Select frame ~320 where tadpole is visible in brightfield</p>
              <FrameSelector
                sessionId={videoSession.session_id}
                videoInfo={videoSession.video_info}
                onFrameSelect={setBrightfieldFrame}
                defaultFrame={320}
                label="Brightfield"
              />
            </div>
          </Grid>
        </Section>
      )}
      
      {(redChannelFrame || brightfieldFrame) && (
        <Section>
          <SectionTitle>Step 3: Draw Bounding Boxes</SectionTitle>
          <TwoColumnGrid>
            {redChannelFrame && (
              <div>
                <h4>Red Channel Frame - Draw box for graft</h4>
                <BoundingBoxCanvas
                  frameImage={redChannelFrame.image}
                  onBoxesChange={setGraftBoxes}
                  defaultLabel="graft"
                />
                <p style={{ marginTop: '10px', color: '#666', fontSize: '14px' }}>
                  Boxes: {graftBoxes.length}
                </p>
              </div>
            )}
            
            {brightfieldFrame && (
              <div>
                <h4>Brightfield Frame - Draw box for tissue/tadpole</h4>
                <BoundingBoxCanvas
                  frameImage={brightfieldFrame.image}
                  onBoxesChange={setTissueBoxes}
                  defaultLabel="tissue"
                />
                <p style={{ marginTop: '10px', color: '#666', fontSize: '14px' }}>
                  Boxes: {tissueBoxes.length}
                </p>
              </div>
            )}
          </TwoColumnGrid>
          
          <div style={{ marginTop: '20px' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '15px' }}>
              <input
                type="checkbox"
                checked={generateHybridMask}
                onChange={(e) => setGenerateHybridMask(e.target.checked)}
              />
              <span>Generate hybrid mask (combine graft + tissue with erosion)</span>
            </label>
            
            <Button 
              primary 
              onClick={runSegmentation} 
              disabled={processing || (graftBoxes.length === 0 && tissueBoxes.length === 0)}
            >
              🎯 Run SAM2 Segmentation
            </Button>
          </div>
        </Section>
      )}
      
      {sam2Results && (
        <Section>
          <SectionTitle>Step 4: Segmentation Results</SectionTitle>
          {sam2Results.segmentations.map((seg, segIdx) => (
            <div key={segIdx} style={{ marginBottom: '30px' }}>
              <h3>{seg.type === 'graft' ? '🔴 Graft Segmentation (Red Channel)' : '🔬 Tissue Segmentation (Brightfield)'}</h3>
              <Grid>
                {seg.result.masks.map((mask, idx) => (
                  <VisualizationCard key={idx}>
                    <h4>{mask.label} (Score: {mask.score.toFixed(3)})</h4>
                    <MaskOverlay 
                      baseImage={seg.frame.image}
                      maskImage={mask.mask_image}
                      box={mask.box}
                      frameDimensions={seg.result.frame_shape}
                    />
                  </VisualizationCard>
                ))}
              </Grid>
            </div>
          ))}
          
          {sam2Results.generateHybridMask && sam2Results.hybridMask && (
            <div style={{ marginTop: '30px' }}>
              <h3>🧬 Hybrid Mask (Combined Graft + Tissue)</h3>
              <div style={{ padding: '15px', backgroundColor: '#e7f3ff', borderRadius: '8px', marginBottom: '15px' }}>
                <h4>Multi-Region Mask</h4>
                <ul style={{ marginLeft: '20px', fontSize: '14px' }}>
                  {Object.entries(sam2Results.hybridMask.regions).map(([value, name]) => (
                    <li key={value}>Region {value}: {name}</li>
                  ))}
                </ul>
              </div>
              <VisualizationCard>
                <h4>Hybrid Mask Visualization</h4>
                <img 
                  src={sam2Results.hybridMask.hybrid_mask} 
                  alt="Hybrid mask" 
                  style={{ maxWidth: '100%', height: 'auto', borderRadius: '4px' }}
                />
              </VisualizationCard>
            </div>
          )}
          
          {sam2Results.generateHybridMask && sam2Results.segmentations.length < 2 && (
            <div style={{ padding: '15px', backgroundColor: '#fff3cd', borderRadius: '8px', marginTop: '20px' }}>
              <p>⚠️ Hybrid mask requires both graft and tissue segmentations</p>
              <p style={{ fontSize: '14px', color: '#666', marginTop: '8px' }}>
                Please segment both red channel (graft) and brightfield (tissue) frames
              </p>
            </div>
          )}
          
          {!sam2Results.generateHybridMask && sam2Results.segmentations.length === 2 && (
            <div style={{ padding: '15px', backgroundColor: '#e7f3ff', borderRadius: '8px', marginTop: '20px' }}>
              <p>✓ Both segmentations completed</p>
              <p style={{ fontSize: '14px', color: '#666', marginTop: '8px' }}>
                Enable "Generate hybrid mask" option and re-run segmentation to create multi-region mask
              </p>
            </div>
          )}
        </Section>
      )}
      
      {sam2Results && (
        <Section>
          <SectionTitle>Step 5: Upload PIV Data</SectionTitle>
          <input
            type="file"
            accept=".txt"
            onChange={handlePivUpload}
            disabled={processing}
          />
          {pivSession && (
            <div style={{ marginTop: '15px' }}>
              <p>✓ PIV file loaded: {pivSession.filename}</p>
              <p>Data points: {pivSession.num_points}</p>
            </div>
          )}
          
          {pivSession && (
            <div style={{ marginTop: '20px' }}>
              <Button onClick={runAnalysis} disabled={processing}>
                📊 Run PIV Analysis
              </Button>
            </div>
          )}
        </Section>
      )}
      
      {analysisResults && (
        <Section>
          <SectionTitle>Step 6: Analysis Results</SectionTitle>
          <ResultsContainer>
            <h3>Visualizations</h3>
            <VisualizationGrid>
              <VisualizationCard>
                <h4>Quiver Plot</h4>
                <VisualizationImage src={analysisResults.visualizations.quiver} alt="Quiver plot" />
              </VisualizationCard>
              
              <VisualizationCard>
                <h4>Polar Rose Plot</h4>
                <VisualizationImage src={analysisResults.visualizations.polar_rose} alt="Polar rose" />
              </VisualizationCard>
              
              <VisualizationCard>
                <h4>Magnitude Distribution</h4>
                <VisualizationImage src={analysisResults.visualizations.magnitude} alt="Magnitude" />
              </VisualizationCard>
            </VisualizationGrid>
            
            <h3 style={{ marginTop: '30px' }}>Region Statistics</h3>
            {analysisResults.region_stats.map((stat, idx) => (
              <div key={idx} style={{ 
                marginBottom: '15px', 
                padding: '15px', 
                backgroundColor: '#f8f9fa',
                borderRadius: '8px'
              }}>
                <h4>{stat.label}</h4>
                <p>Points: {stat.num_points}</p>
                <p>Magnitude: μ = {stat.magnitude.mean.toFixed(3)}, σ = {stat.magnitude.std.toFixed(3)}</p>
                <p>Direction: {stat.direction.mean_degrees.toFixed(1)}° ± {stat.direction.std_degrees.toFixed(1)}°</p>
              </div>
            ))}
          </ResultsContainer>
        </Section>
      )}
    </AppContainer>
  );
}

export default App;
