import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import styled from 'styled-components';
import { videoAPI } from '../services/api';

const DropzoneContainer = styled.div`
  border: 2px dashed ${props => props.isDragActive ? '#007bff' : '#ccc'};
  border-radius: 8px;
  padding: 40px;
  text-align: center;
  cursor: pointer;
  background-color: ${props => props.isDragActive ? '#f0f8ff' : '#fafafa'};
  transition: all 0.3s ease;
  
  &:hover {
    border-color: #007bff;
    background-color: #f0f8ff;
  }
`;

const UploadText = styled.p`
  margin: 10px 0;
  color: #666;
  font-size: 16px;
`;

const ProgressBar = styled.div`
  width: 100%;
  height: 20px;
  background-color: #e0e0e0;
  border-radius: 10px;
  overflow: hidden;
  margin-top: 20px;
`;

const ProgressFill = styled.div`
  height: 100%;
  background-color: #007bff;
  transition: width 0.3s ease;
  width: ${props => props.progress}%;
`;

const VideoInfo = styled.div`
  margin-top: 20px;
  padding: 15px;
  background-color: #f8f9fa;
  border-radius: 8px;
  text-align: left;
`;

const VideoUploader = ({ onUploadComplete }) => {
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [videoInfo, setVideoInfo] = useState(null);
  const [error, setError] = useState(null);

  const onDrop = useCallback(async (acceptedFiles) => {
    if (acceptedFiles.length === 0) return;
    
    const file = acceptedFiles[0];
    setUploading(true);
    setProgress(0);
    setError(null);
    
    try {
      // Simulate progress
      const progressInterval = setInterval(() => {
        setProgress(prev => Math.min(prev + 10, 90));
      }, 200);
      
      const result = await videoAPI.upload(file);
      
      clearInterval(progressInterval);
      setProgress(100);
      setVideoInfo(result.video_info);
      
      if (onUploadComplete) {
        onUploadComplete(result);
      }
      
    } catch (err) {
      console.error('Upload error:', err);
      setError(err.response?.data?.detail || 'Upload failed');
    } finally {
      setUploading(false);
    }
  }, [onUploadComplete]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'video/*': ['.mp4', '.avi', '.mov', '.mkv']
    },
    multiple: false,
    disabled: uploading
  });

  return (
    <div>
      <DropzoneContainer {...getRootProps()} isDragActive={isDragActive}>
        <input {...getInputProps()} />
        {isDragActive ? (
          <UploadText>Drop the video file here...</UploadText>
        ) : (
          <>
            <UploadText>📹 Drag and drop a video file here</UploadText>
            <UploadText>or click to select</UploadText>
            <small>Supported formats: MP4, AVI, MOV, MKV</small>
          </>
        )}
      </DropzoneContainer>
      
      {uploading && (
        <ProgressBar>
          <ProgressFill progress={progress} />
        </ProgressBar>
      )}
      
      {error && (
        <div style={{ marginTop: '15px', color: 'red' }}>
          Error: {error}
        </div>
      )}
      
      {videoInfo && (
        <VideoInfo>
          <h4>Video Information</h4>
          <p><strong>Resolution:</strong> {videoInfo.width} × {videoInfo.height}</p>
          <p><strong>Total Frames:</strong> {videoInfo.total_frames}</p>
          <p><strong>FPS:</strong> {videoInfo.fps.toFixed(2)}</p>
          <p><strong>Duration:</strong> {videoInfo.duration}s</p>
        </VideoInfo>
      )}
    </div>
  );
};

export default VideoUploader;
