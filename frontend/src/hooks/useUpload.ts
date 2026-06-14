import { useState, useCallback } from 'react';
import toast from 'react-hot-toast';
import api from '../api/client';
import { Document } from '../types';

export function useUpload() {
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploaded, setUploaded] = useState<Document[]>([]);

  const addFiles = useCallback((newFiles: File[]) => {
    setFiles(prev => {
      const existing = new Set(prev.map(f => f.name + f.size));
      const unique = newFiles.filter(f => !existing.has(f.name + f.size));
      return [...prev, ...unique];
    });
  }, []);

  const removeFile = useCallback((index: number) => {
    setFiles(prev => prev.filter((_, i) => i !== index));
  }, []);

  const clearFiles = useCallback(() => {
    setFiles([]);
  }, []);

  const upload = useCallback(async () => {
    if (files.length === 0) return [];

    setUploading(true);
    const results: Document[] = [];

    try {
      for (const file of files) {
        const formData = new FormData();
        formData.append('file', file);

        const { data } = await api.post<Document>('/upload', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
          onUploadProgress: (e) => {
            // Progress handled per file
          },
        });
        results.push(data);
      }

      setUploaded(results);
      setFiles([]);
      toast.success(`成功上传 ${results.length} 个文件`);
    } catch (err: any) {
      const msg = err?.response?.data?.detail || err?.message || '上传失败';
      toast.error(msg);
    } finally {
      setUploading(false);
    }

    return results;
  }, [files]);

  return { files, uploading, uploaded, addFiles, removeFile, clearFiles, upload };
}
