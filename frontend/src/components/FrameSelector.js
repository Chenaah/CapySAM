import React, { useState, useEffect } from 'react';
import styled from 'styled-components';
import ReactSlider from 'react-slider';
import { videoAPI } from '../services/api';

const Container = styled.div`
  padding: 20px;
  background-color: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
`;

const SliderContainer = styled.div`
  margin: 30px 0;
`;

const StyledSlider = styled(ReactSlider)`
  width: 100%;
  height: 8px;
`;

const StyledThumb = styled.div`
  height: 25px;
  width: 25px;
  background-color: #007bff;
  border-radius: 50%;
  cursor: grab;
  top: -9px;
  
  &:active {
    cursor: grabbing;
  }
`;

const StyledTrack = styled.div`
  top: 0;
  bottom: 0;
  background: ${props => props.index === 0 ? '#007bff' : '#ddd'};
  border-radius: 999px;
`;

const FrameDisplay = styled.div`
  display: flex;
  gap: 20px;
  margin-top: 30px;
`;

const FramePreview = styled.div`
  flex: 1;
  text-align: center;
`;

const FrameImage = styled.img`
  max-width: 100%;
  height: auto;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.2);
`;

const ChannelSelector = styled.div`
  margin: 15px 0;
  display: flex;
  gap: 10px;
  justify-content: center;
`;

const ChannelButton = styled.button`
  padding: 8px 16px;
  border: 2px solid ${props => props.active ? '#007bff' : '#ddd'};
  background-color: ${props => props.active ? '#007bff' : '#fff'};
  color: ${props => props.active ? '#fff' : '#333'};
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
  
  &:hover {
    border-color: #007bff;
  }
`;

const FrameSelector = ({ sessionId, videoInfo, onFrameSelect, defaultFrame = 140, label = "Frame" }) => {
  const [frameIndex, setFrameIndex] = useState(defaultFrame);
  const [sliderValue, setSliderValue] = useState(defaultFrame);
  const [channel, setChannel] = useState(null); // Default to RGB for both frames
  const [frameImage, setFrameImage] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadFrame();
  }, [sessionId, frameIndex, channel]);

  const loadFrame = async () => {
    if (!sessionId) return;
    
    setLoading(true);
    try {
      const frame = await videoAPI.getFrame(sessionId, frameIndex, channel);
      setFrameImage(frame.image);
      
      // Notify parent
      if (onFrameSelect) {
        onFrameSelect({
          index: frameIndex,
          channel: channel,
          image: frame.image
        });
      }
    } catch (err) {
      console.error('Error loading frame:', err);
    } finally {
      setLoading(false);
    }
  };

  if (!videoInfo) return null;

  return (
    <Container>
      <h4>{label} Frame: {sliderValue}</h4>
      <SliderContainer>
        <StyledSlider
          min={0}
          max={videoInfo.total_frames - 1}
          value={sliderValue}
          onChange={setSliderValue}
          onAfterChange={setFrameIndex}
          renderThumb={(props) => <StyledThumb {...props} />}
          renderTrack={(props, state) => <StyledTrack {...props} index={state.index} />}
        />
      </SliderContainer>
      
      <ChannelSelector>
        <span>Channel:</span>
        <ChannelButton active={channel === 'red'} onClick={() => setChannel('red')}>
          Red
        </ChannelButton>
        <ChannelButton active={channel === 'green'} onClick={() => setChannel('green')}>
          Green
        </ChannelButton>
        <ChannelButton active={channel === 'blue'} onClick={() => setChannel('blue')}>
          Blue
        </ChannelButton>
        <ChannelButton active={channel === null} onClick={() => setChannel(null)}>
          All (RGB)
        </ChannelButton>
      </ChannelSelector>
      
      {loading && <p>Loading frame...</p>}
      
      {frameImage && !loading && (
        <FramePreview>
          <FrameImage src={frameImage} alt={`${label} frame ${frameIndex}`} />
        </FramePreview>
      )}
    </Container>
  );
};

export default FrameSelector;
