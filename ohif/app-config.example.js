window.config = {
  routerBasename: '/viewer',
  showStudyList: true,

  dataSources: [{
    namespace: '@ohif/extension-default.dataSourcesModule.dicomweb',
    sourceName: 'dicomweb',
    configuration: {
      friendlyName: 'HCE-MedPro PACS',
      name: 'orthanc',
      wadoUriRoot: '/pacs/wado',
      qidoRoot: '/pacs/dicom-web',
      wadoRoot: '/pacs/dicom-web',
      qidoSupportsIncludeField: false,
      imageRendering: 'wadors',
      thumbnailRendering: 'wadors',
      enableStudyLazyLoad: true,
      supportsFuzzyMatching: false,
      supportsWildcard: true,
      omitQuotationForMultipartRequest: true,
      requestOptions: {
        // IMPORTANTE: Reemplazar por ORTHANC_OHIF_PASS de su archivo .env
        // Nota: Orthanc normaliza underscores en nombres de usuario vía env vars.
        auth: 'ohifviewer:CAMBIAR_ORTHANC_OHIF_PASS',
      },
    },
  }],

  defaultDataSourceName: 'dicomweb',

  hotkeys: [
    { commandName: 'incrementActiveViewport', label: 'Siguiente', keys: ['ArrowRight'] },
    { commandName: 'decrementActiveViewport', label: 'Anterior', keys: ['ArrowLeft'] },
    { commandName: 'rotateViewportCW', label: 'Rotar', keys: ['r'] },
    { commandName: 'flipViewportHorizontal', label: 'Espejo H', keys: ['h'] },
    { commandName: 'flipViewportVertical', label: 'Espejo V', keys: ['v'] },
    { commandName: 'toggleCine', label: 'Cine', keys: ['Space'] },
    { commandName: 'invertViewport', label: 'Invertir', keys: ['i'] },
    { commandName: 'resetViewport', label: 'Reset', keys: ['Escape'] },
  ],
};
