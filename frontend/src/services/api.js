import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

// Video API
export const videoAPI = {
  upload: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await axios.post(`${API_BASE_URL}/video/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return response.data;
  },
  
  getInfo: async (sessionId) => {
    const response = await axios.get(`${API_BASE_URL}/video/${sessionId}/info`);
    return response.data;
  },
  
  getFrame: async (sessionId, frameIndex, channel = null) => {
    const params = channel ? { channel } : {};
    const response = await axios.get(
      `${API_BASE_URL}/video/${sessionId}/frame/${frameIndex}`,
      { params }
    );
    return response.data;
  },
  
  getThumbnails: async (sessionId, count = 10) => {
    const response = await axios.get(
      `${API_BASE_URL}/video/${sessionId}/thumbnails`,
      { params: { count } }
    );
    return response.data;
  }
};

// SAM2 API
export const sam2API = {
  segment: async (sessionId, frameIndex, boxes, channel = null, modelSize = 'large') => {
    const response = await axios.post(`${API_BASE_URL}/sam2/segment`, {
      session_id: sessionId,
      frame_index: frameIndex,
      channel,
      boxes,
      model_size: modelSize
    });
    return response.data;
  },
  
  generateHybridMask: async (graftResultId, tissueResultId, erosionIterations = [30, 60, 90]) => {
    const response = await axios.post(`${API_BASE_URL}/sam2/generate-hybrid-mask`, {
      graft_result_id: graftResultId,
      tissue_result_id: tissueResultId,
      erosion_iterations: erosionIterations
    });
    return response.data;
  },
  
  getResults: async (resultId) => {
    const response = await axios.get(`${API_BASE_URL}/sam2/results/${resultId}`);
    return response.data;
  }
};

// PIV API
export const pivAPI = {
  upload: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await axios.post(`${API_BASE_URL}/piv/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return response.data;
  },
  
  getInfo: async (sessionId) => {
    const response = await axios.get(`${API_BASE_URL}/piv/${sessionId}/info`);
    return response.data;
  }
};

// Analysis API
export const analysisAPI = {
  run: async (pivSessionId, sam2ResultId, maskType = 'hybrid', maskConfig = null) => {
    const response = await axios.post(`${API_BASE_URL}/analysis/run`, {
      piv_session_id: pivSessionId,
      sam2_result_id: sam2ResultId,
      mask_type: maskType,
      mask_config: maskConfig
    });
    return response.data;
  },
  
  getResults: async (analysisId) => {
    const response = await axios.get(`${API_BASE_URL}/analysis/results/${analysisId}`);
    return response.data;
  },
  
  downloadFile: (analysisId, filename) => {
    return `${API_BASE_URL}/analysis/download/${analysisId}/${filename}`;
  }
};
