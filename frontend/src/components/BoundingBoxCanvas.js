import React, { useState, useRef, useEffect } from 'react';
import { Stage, Layer, Image as KonvaImage, Rect, Text } from 'react-konva';
import styled from 'styled-components';

const Container = styled.div`
  padding: 20px;
  background-color: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
`;

const CanvasContainer = styled.div`
  border: 2px solid #ddd;
  border-radius: 8px;
  overflow: hidden;
  display: inline-block;
  margin: 20px 0;
`;

const Controls = styled.div`
  margin: 15px 0;
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
`;

const Button = styled.button`
  padding: 10px 20px;
  background-color: ${props => props.primary ? '#007bff' : '#6c757d'};
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
  
  &:hover {
    background-color: ${props => props.primary ? '#0056b3' : '#5a6268'};
  }
  
  &:disabled {
    background-color: #ccc;
    cursor: not-allowed;
  }
`;

const LabelInput = styled.input`
  padding: 8px;
  border: 1px solid #ddd;
  border-radius: 4px;
  margin-right: 10px;
`;

const BoxList = styled.div`
  margin-top: 20px;
  padding: 15px;
  background-color: #f8f9fa;
  border-radius: 8px;
`;

const BoxItem = styled.div`
  padding: 10px;
  margin: 5px 0;
  background-color: white;
  border-left: 4px solid ${props => props.color};
  border-radius: 4px;
  display: flex;
  justify-content: space-between;
  align-items: center;
`;

const BoundingBoxCanvas = ({ frameImage, onBoxesChange, defaultLabel = 'graft' }) => {
  const [image, setImage] = useState(null);
  const [boxes, setBoxes] = useState([]);
  const [isDrawing, setIsDrawing] = useState(false);
  const [currentBox, setCurrentBox] = useState(null);
  const [selectedBox, setSelectedBox] = useState(null);
  const [currentLabel, setCurrentLabel] = useState(defaultLabel);
  const [canvasSize, setCanvasSize] = useState({ width: 800, height: 600 });
  const [scale, setScale] = useState(1); // Track the scale factor
  const stageRef = useRef(null);

  const colors = {
    'graft': '#ff0000',
    'tissue': '#00ff00',
    'other': '#0000ff'
  };

  useEffect(() => {
    if (frameImage) {
      const img = new window.Image();
      img.src = frameImage;
      img.onload = () => {
        setImage(img);
        // Adjust canvas size to image
        const maxWidth = 800;
        const scaleValue = Math.min(1, maxWidth / img.width);
        setScale(scaleValue); // Store the scale factor
        setCanvasSize({
          width: img.width * scaleValue,
          height: img.height * scaleValue
        });
      };
    }
  }, [frameImage]);

  useEffect(() => {
    if (onBoxesChange) {
      // Convert boxes to API format, scaling coordinates back to original image size
      const apiBoxes = boxes.map(box => ({
        x1: Math.round(box.x / scale),
        y1: Math.round(box.y / scale),
        x2: Math.round((box.x + box.width) / scale),
        y2: Math.round((box.y + box.height) / scale),
        label: box.label
      }));
      onBoxesChange(apiBoxes);
    }
  }, [boxes, onBoxesChange, scale]);

  const handleMouseDown = (e) => {
    if (selectedBox !== null) return; // Don't draw if editing
    
    const stage = stageRef.current;
    const point = stage.getPointerPosition();
    
    setIsDrawing(true);
    setCurrentBox({
      x: point.x,
      y: point.y,
      width: 0,
      height: 0,
      label: currentLabel,
      color: colors[currentLabel] || '#000000'
    });
  };

  const handleMouseMove = (e) => {
    if (!isDrawing) return;
    
    const stage = stageRef.current;
    const point = stage.getPointerPosition();
    
    setCurrentBox(prev => ({
      ...prev,
      width: point.x - prev.x,
      height: point.y - prev.y
    }));
  };

  const handleMouseUp = () => {
    if (!isDrawing) return;
    
    setIsDrawing(false);
    
    if (currentBox && Math.abs(currentBox.width) > 10 && Math.abs(currentBox.height) > 10) {
      // Normalize box (handle negative dimensions)
      const normalizedBox = {
        x: currentBox.width < 0 ? currentBox.x + currentBox.width : currentBox.x,
        y: currentBox.height < 0 ? currentBox.y + currentBox.height : currentBox.y,
        width: Math.abs(currentBox.width),
        height: Math.abs(currentBox.height),
        label: currentBox.label,
        color: currentBox.color,
        id: Date.now()
      };
      
      setBoxes(prev => [...prev, normalizedBox]);
    }
    
    setCurrentBox(null);
  };

  const deleteBox = (id) => {
    setBoxes(prev => prev.filter(box => box.id !== id));
    if (selectedBox === id) setSelectedBox(null);
  };

  const clearAll = () => {
    setBoxes([]);
    setCurrentBox(null);
    setSelectedBox(null);
  };

  const BoxShape = ({ box, isSelected, onClick }) => (
    <>
      <Rect
        x={box.x}
        y={box.y}
        width={box.width}
        height={box.height}
        stroke={box.color}
        strokeWidth={isSelected ? 3 : 2}
        fill="transparent"
        onClick={onClick}
        onTap={onClick}
      />
      <Text
        x={box.x}
        y={box.y - 20}
        text={box.label}
        fontSize={14}
        fill={box.color}
        fontStyle="bold"
      />
    </>
  );

  return (
    <Container>
      <h3>Draw Bounding Boxes</h3>
      
      <Controls>
        <div>
          <LabelInput
            type="text"
            value={currentLabel}
            onChange={(e) => setCurrentLabel(e.target.value)}
            placeholder="Box label"
          />
          <span>Current label: <strong style={{ color: colors[currentLabel] }}>{currentLabel}</strong></span>
        </div>
        
        <Button onClick={clearAll}>Clear All Boxes</Button>
        
        <div>
          <small>Click and drag to draw a box. Label it before drawing.</small>
        </div>
      </Controls>
      
      <CanvasContainer>
        <Stage
          width={canvasSize.width}
          height={canvasSize.height}
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          onTouchStart={handleMouseDown}
          onTouchMove={handleMouseMove}
          onTouchEnd={handleMouseUp}
          ref={stageRef}
        >
          <Layer>
            {image && (
              <KonvaImage
                image={image}
                width={canvasSize.width}
                height={canvasSize.height}
              />
            )}
            
            {boxes.map(box => (
              <BoxShape
                key={box.id}
                box={box}
                isSelected={selectedBox === box.id}
                onClick={() => setSelectedBox(box.id)}
              />
            ))}
            
            {currentBox && (
              <Rect
                x={currentBox.x}
                y={currentBox.y}
                width={currentBox.width}
                height={currentBox.height}
                stroke={currentBox.color}
                strokeWidth={2}
                fill="transparent"
                dash={[5, 5]}
              />
            )}
          </Layer>
        </Stage>
      </CanvasContainer>
      
      {boxes.length > 0 && (
        <BoxList>
          <h4>Drawn Boxes ({boxes.length})</h4>
          {boxes.map(box => (
            <BoxItem key={box.id} color={box.color}>
              <div>
                <strong>{box.label}</strong>
                <span style={{ marginLeft: '10px', color: '#666' }}>
                  ({Math.round(box.x)}, {Math.round(box.y)}) → 
                  ({Math.round(box.x + box.width)}, {Math.round(box.y + box.height)})
                </span>
              </div>
              <Button onClick={() => deleteBox(box.id)}>Delete</Button>
            </BoxItem>
          ))}
        </BoxList>
      )}
    </Container>
  );
};

export default BoundingBoxCanvas;
